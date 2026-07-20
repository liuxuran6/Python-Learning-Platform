from typing import TypedDict, Optional, Any, Dict
import re
import os
import asyncio
from contextvars import ContextVar
from datetime import datetime
from langgraph.graph import StateGraph, END

from llm.spark_client import client
from agents import GameMasterAgent, ProfilerAgent, PlannerAgent
from agents.quiz_master import QuizMasterAgent
from agents.recommender import RecommenderAgent
from models import Record as StudyRecord, LevelProgress, LevelTemplate
from knowledge.question_bank import get_practice_questions, get_boss_questions
from knowledge.video_library import get_recommended_videos
from knowledge.lesson_content import get_lesson_content
from knowledge.profile_store import add_record


# ── 智能体协同 trace 事件系统 ─────────────────────────
# SSE 模式下 API 层设置 queue、handler 通过 emit_trace 推送事件；
# 非 SSE 模式下 queue 为 None，emit_trace 静默不发。

_trace_queue: ContextVar[Optional[asyncio.Queue]] = ContextVar("_trace_queue", default=None)


def emit_trace(agent: str, icon: str, action: str, detail: str = "") -> None:
    """在当前执行上下文里推送一条协同事件到 SSE 队列。非 SSE 模式下无副作用。"""
    q = _trace_queue.get()
    if q is None:
        return
    try:
        q.put_nowait({
            "agent": agent,
            "icon": icon,
            "action": action,
            "detail": detail,
        })
    except Exception:
        pass


def set_trace_queue(q: Optional[asyncio.Queue]) -> None:
    """SSE 端点调用，将 queue 注入当前 ContextVar。"""
    _trace_queue.set(q)
from config import settings


class TutorState(TypedDict):
    student_id: int
    message: str
    context: Dict[str, Any]
    intent: str
    response: str
    level_id: Optional[int]
    phase: Optional[str]
    kp: Optional[str]
    db_session: Any
    interactive: Optional[Dict[str, Any]]


INTENTS = [
    "进入关卡", "开始练习", "答题", "挑战Boss", "求助", "自由提问", "闲聊",
    "进入学习阶段", "完成学习", "完成练习", "查看地图", "查看报告", "继续",
    "自测一下"
]

INTENT_NODE_MAP = {
    "进入关卡": "handle_enter_level",
    "开始练习": "handle_start_practice",
    "答题": "handle_answer",
    "挑战Boss": "handle_boss",
    "求助": "handle_help",
    "自由提问": "handle_free_question",
    "闲聊": "handle_chitchat",
    "进入学习阶段": "handle_enter_level",
    "完成学习": "handle_complete_learn",
    "完成练习": "handle_complete_practice",
    "查看地图": "handle_view_map",
    "查看报告": "handle_view_report",
    "继续": "handle_continue",
    "自测一下": "handle_auto_quiz",
}

_current_questions: Dict[int, list] = {}


def _get_agents(db_session) -> Dict[str, Any]:
    return {
        "game_master": GameMasterAgent(client, db_session),
        "quiz_master": QuizMasterAgent(client, db_session),
        "recommender": RecommenderAgent(client, db_session),
        "profiler": ProfilerAgent(client, db_session),
        "planner": PlannerAgent(client, db_session),
    }


def _extract_answer(message: str) -> str:
    """
    从用户消息中提取答案。
    处理多种输入形式："A"、"a"、"选A"、"第1题B"、"1"、"答案是C"
    对于代码题/开放题，返回原文。
    """
    msg = message.strip()
    if not msg:
        return ""

    # 策略1: 单字母 A-D（或数字 0-3）
    if len(msg) == 1:
        if msg.upper() in "ABCD":
            return msg.upper()
        try:
            num = int(msg)
            if 0 <= num <= 3:
                return chr(ord('A') + num)
        except ValueError:
            pass

    # 代码关键字检测 — 看起来像代码，直接返回原文
    import re

    code_patterns = [
        r'\bdef\s', r'\bclass\s', r'\bimport\s', r'\bfrom\s\w+\s+import',
        r'\bprint\s*\(', r'\bfor\s+\w+\s+in', r'\bwhile\s', r'\bif\s',
        r'\belse\s*:', r'\belif\s', r'\breturn\s', r'\brange\s*\(',
        r'\blen\s*\(', r'\b\d+\s*[+\-*/]', r'[=<>!]=?',
    ]
    for pat in code_patterns:
        if re.search(pat, msg):
            return msg

    # 策略2: "选A"、"是B"、"答案C"、"选a"、"第一题B" 等中文引导模式
    m = re.search(r'(?:选|是|答|答案|第[一二三四五六七八九十]+题)\s*(?P<a>[A-Da-d])', msg)
    if m:
        return m.group('a').upper()

    # 策略3: 独立的大写字母 A-D（不是单词的一部分），如 "A."、"选 B"
    # 只有当字母上下文中没有其他普通字母时才认为是选项
    m = re.search(r'(?<![A-Za-z])\s*(?P<a>[A-Da-d])\s*[\s.,、。，]', msg)
    if m and len(msg) <= 15:
        return m.group('a').upper()
    # 更保守：只有当消息很短（<=4字符）时才提取孤立的 A-D
    m = re.search(r'(?<![A-Za-z])\s*(?P<a>[A-Da-d])\s*(?![A-Za-z])', msg)
    if m and len(msg) <= 4:
        return m.group('a').upper()

    # 策略4: 纯数字 0-3 (对应 A-D)
    try:
        num = int(msg)
        if 0 <= num <= 3:
            return chr(ord('A') + num)
    except ValueError:
        pass

    # 策略5: "答案是 1" 这种
    m = re.search(r'(?:选|是|答|答案)\s*(?P<n>[0-3])', msg)
    if m:
        return chr(ord('A') + int(m.group('n')))

    # 策略6: 无法识别 — 返回原文
    return msg


def _render_options(options) -> str:
    """把选项列表渲染成带 A/B/C/D 前缀的多行文本。
    如果选项已经带前缀（如 "A. xxx" 或 "A、xxx"），则不重复加。
    """
    if not options:
        return ""
    letters = ["A", "B", "C", "D", "E", "F"]
    lines = []
    for i, opt in enumerate(options):
        opt_str = str(opt).strip()
        # 已带 A/B/C 类前缀
        has_prefix = (
            len(opt_str) >= 2
            and opt_str[0].upper() in "ABCDEF"
            and opt_str[1] in ".、 :.:)"
        )
        if has_prefix:
            lines.append(f"  {opt_str}")
        else:
            letter = letters[i] if i < len(letters) else str(i + 1)
            lines.append(f"  {letter}. {opt_str}")
    return "\n".join(lines) + "\n"


def _build_interactive(question: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """从题目 dict 构造 interactive 负载，供前端渲染点击按钮。
    - 无 options 或 options 非法返回 None（前端不会渲染按钮）
    - 剥掉选项文本可能已有的 A. / A、 前缀，保证前端显示统一
    """
    if not question:
        return None
    opts = question.get("options") or []
    if not opts or not isinstance(opts, list):
        return None

    def _strip_prefix(s: str) -> str:
        s = str(s).strip()
        if len(s) >= 2 and s[0].upper() in "ABCDEF" and s[1] in ".、 :.:)":
            # 剥掉前缀（可能是 "A. xxx" 或 "A、 xxx"）
            return s[2:].strip()
        return s

    return {
        "type": "choice",
        "question_id": question.get("id"),
        "options": [_strip_prefix(o) for o in opts],
    }


def _keyword_intent_match(message: str, context: Dict[str, Any]) -> str:
    msg = message.lower()
    current_phase = context.get("phase", "")

    # 明确"想要一道题"（自测/考考我） — 必须优先于"开始练习"和"答题"，
    # 避免"给我出个题"被误判为"开始练习"或"答题"
    if any(kw in msg for kw in [
        "考考我", "自测", "测一下", "出个题", "给我出题", "给我出个题",
        "来一题", "来一道", "出一道", "考我一下", "试一下", "试试我"
    ]):
        return "自测一下"

    if any(kw in msg for kw in ["地图", "关卡列表", "进度"]):
        return "查看地图"
    if any(kw in msg for kw in ["报告", "统计", "学习情况", "数据"]):
        return "查看报告"
    if any(kw in msg for kw in ["帮帮我", "不会", "讲解", "解释", "求助", "不懂"]):
        return "求助"
    if any(kw in msg for kw in ["boss", "挑战", "boss战"]):
        return "挑战Boss"
    if any(kw in msg for kw in ["开始练习", "开始做题", "做题吧", "练习吧"]):
        return "开始练习"
    if any(kw in msg for kw in ["学习", "看课", "进入学习", "开始学习"]):
        return "进入学习阶段"
    if any(kw in msg for kw in ["学完了", "完成学习", "看完了", "学好了"]):
        return "完成学习"
    if any(kw in msg for kw in ["做完了", "完成练习", "练习完了"]):
        return "完成练习"
    if any(kw in msg for kw in ["进入", "第", "关", "关卡"]):
        return "进入关卡"
    if any(kw in msg for kw in ["继续", "接着", "下一步"]):
        return "继续"

    # 答题：严格要求消息短且是纯字母/数字答案，避免长句被误判
    stripped = message.strip()
    if len(stripped) == 1 and stripped.upper() in "ABCD":
        return "答题"
    if len(stripped) <= 3 and any(stripped.upper().startswith(l) for l in "ABCD"):
        return "答题"

    if any(kw in msg for kw in ["你好", "嗨", "哈哈", "谢谢", "加油"]):
        return "闲聊"

    # 关卡内的短句兜底为答题（仅当消息很短，避免把"给我出个题"这种带 phase 的长句吃进去）
    if (current_phase == "practice" or current_phase == "boss") and len(stripped) <= 4:
        return "答题"
    return "自由提问"


def load_context(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    agents = _get_agents(db)

    emit_trace("辅导员", "👨‍🏫", "加载上下文", "读取学生画像和当前关卡进度")

    current = agents["game_master"].get_current_level(student_id)
    map_state = agents["game_master"].get_map_state(student_id)

    context = {
        "student_id": student_id,
        "current_level": current,
        "map_state": map_state,
        "level_id": current["level_id"] if current else None,
        "phase": current["phase"] if current else None,
        "kp": current["kp"] if current else None,
    }

    level_id = current["level_id"] if current else None
    phase = current["phase"] if current else None
    kp = current["kp"] if current else None

    if kp:
        emit_trace("游戏主持人", "🎮", "定位当前关卡", f"当前知识点：{kp}，阶段：{phase}")

    return {"context": context, "level_id": level_id, "phase": phase, "kp": kp}


def recognize_intent(state: TutorState) -> Dict[str, Any]:
    message = state["message"]
    context = state.get("context", {})
    intent = ""

    emit_trace("辅导员", "🧠", "意图识别", "分析你的消息，判断该调用哪个智能体")

    if settings.LLM_API_KEY:
        system_prompt = f"""你是一个学习助手的意图分类器。请将用户的消息分类到以下意图之一：
{', '.join(INTENTS)}

当前上下文：
- 学生当前关卡：{context.get('level_id', '无')}
- 当前阶段：{context.get('phase', '无')}
- 当前知识点：{context.get('kp', '无')}

判定规则（严格遵守）：
1. 「答题」只能用于用户消息**看起来像 A/B/C/D 单字符**、纯数字选项、或明显是 Python 代码。
2. 用户说「给我出个题」「考考我」「来一道」这类明确要题的话 → 「自测一下」，不是「答题」也不是「开始练习」。
3. 用户说「帮帮我」「不会」「不懂」→ 「求助」。
4. 只有当消息就是像 def/return/if 这样的代码片段，或者是选项字母时，才判「答题」。
5. 其它一般性问题（"什么是列表""怎么用切片"）→ 「自由提问」。

请只返回意图名称，不要返回其他内容。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ]
        intent = client.chat(messages, temperature=0.1).strip()
        if intent not in INTENTS:
            intent = _keyword_intent_match(message, context)
    else:
        intent = _keyword_intent_match(message, context)

    emit_trace("辅导员", "✓", "意图确认", f"识别为「{intent}」")
    return {"intent": intent}


def handle_enter_level(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    message = state["message"]
    context = state.get("context", {})
    agents = _get_agents(db)

    level_id = context.get("level_id")
    level_match = re.search(r'第\s*(\d+)\s*关', message)
    num_match = re.search(r'\b(\d+)\b', message)
    if level_match:
        target_num = int(level_match.group(1))
        level = db.query(LevelTemplate).filter(LevelTemplate.order_num == target_num).first()
        if level:
            level_id = level.id
    elif num_match and not level_id:
        target_num = int(num_match.group(1))
        level = db.query(LevelTemplate).filter(LevelTemplate.order_num == target_num).first()
        if level:
            level_id = level.id

    if not level_id:
        emit_trace("规划师", "🗺️", "路径规划", "根据画像和知识图谱推荐下一关")
        current = agents["planner"].get_next_level(student_id, None)
        if current:
            level_id = current["level_id"]

    if not level_id:
        return {"response": "没有找到可进入的关卡，请先完成入学测评。"}

    emit_trace("游戏主持人", "🎮", "进入关卡", f"解锁并进入关卡 #{level_id}")
    result = agents["game_master"].enter_level(student_id, level_id)
    if not result.get("success"):
        return {"response": result.get("error", "进入关卡失败")}

    level = result["level"]
    lesson = result["lesson_content"]
    videos = result["recommended_videos"]
    emit_trace("推荐官", "📚", "视频推荐", f"从视频库检索「{level['kp']}」讲解视频，找到 {len(videos)} 条")

    response = f"🎮 进入关卡：{level['emoji']} {level['name']}\n\n"
    response += f"📚 知识点：{level['kp']}\n"
    if level.get('subtitle'):
        response += f"📝 {level['subtitle']}\n"
    response += f"\n{lesson.get('content', lesson.get('title', ''))}\n\n"
    if videos:
        response += "🎥 **推荐视频**：\n"
        for i, v in enumerate(videos[:2], 1):
            title = v.get('title', '')
            duration = v.get('duration', '')
            url = v.get('url', '')
            if url:
                response += f"{i}. [{title}]({url}) · {duration}\n"
            else:
                response += f"{i}. {title} · {duration}\n"
    response += "\n学习完成后告诉我「完成学习」即可进入练习阶段！"

    _current_questions.pop(student_id, None)

    return {
        "response": response,
        "level_id": level_id,
        "phase": result["current_phase"],
        "kp": level["kp"]
    }


def handle_start_practice(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    level_id = state.get("level_id")
    kp = state.get("kp")
    agents = _get_agents(db)

    if not level_id or not kp:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            level_id = current["level_id"]
            kp = current["kp"]
        else:
            return {"response": "请先进入一个关卡。"}

    progress = db.query(LevelProgress).filter(
        LevelProgress.student_id == student_id,
        LevelProgress.level_id == level_id
    ).first()

    if not progress or not progress.learn_completed:
        result = agents["game_master"].complete_phase(student_id, level_id, "learn")
        if not result.get("success"):
            return {"response": "请先完成学习阶段哦！"}

    emit_trace("游戏主持人", "🎮", "切换到练习阶段", "更新关卡进度")
    result = agents["game_master"].start_phase(student_id, level_id, "practice")
    if not result.get("success"):
        return {"response": result.get("error", "开始练习失败")}

    emit_trace("出题官", "📝", "抽取练习题", f"从题库按「{kp}」抽 3 道练习题")
    questions = get_practice_questions(db, kp, count=3) if kp else []
    _current_questions[student_id] = questions

    if not questions:
        return {"response": "该知识点暂时没有练习题，请换个知识点试试。", "phase": "practice"}

    # 只显示第 1 道题；剩余题目在答完后逐一出现
    total = len(questions)
    first_q = questions[0]
    response = f"✏️ 练习开始！共 {total} 道题，一次答一道。\n\n"
    response += f"第1题：{first_q['question']}\n"
    if first_q.get("options"):
        response += _render_options(first_q["options"])
    response += "\n👇 点选项作答，或直接输入 A/B/C/D"

    interactive = _build_interactive(first_q)
    return {"response": response, "phase": "practice", "interactive": interactive}


def handle_answer(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    message = state["message"].strip().upper()
    level_id = state.get("level_id")
    kp = state.get("kp")
    phase = state.get("phase", "practice")
    agents = _get_agents(db)

    questions = _current_questions.get(student_id, [])
    if not questions:
        if phase == "boss":
            questions = get_boss_questions(db, kp, count=3) if kp else []
        else:
            questions = get_practice_questions(db, kp, count=3) if kp else []
        _current_questions[student_id] = list(questions)
        if not questions:
            return {"response": "当前没有题目，请先说「开始练习」。"}

    current_q = questions[0] if questions else None
    if not current_q:
        return {"response": "题目已做完，请说「继续」。"}

    user_answer = _extract_answer(message)

    # 如果用户发了完整句子（如"选A"、"B是对的"），截取选项字母
    if len(user_answer) > 1 and not current_q.get("options"):
        # 代码题/开放题：把整段作为答案
        pass
    elif len(user_answer) > 1 and current_q.get("options"):
        # 选择题但发了多字符，尝试再匹配一次
        user_answer = _extract_answer(message)
    emit_trace("出题官", "📝", "判定答案", f"对比正确答案，评估你的作答")
    judge = agents["quiz_master"].judge_answer(current_q, user_answer)
    is_correct = judge["is_correct"]
    feedback = judge["feedback"]
    xp_gain = 5 if is_correct else 0

    response = f"{'✅' if is_correct else '❌'} {feedback}\n\n"
    if xp_gain > 0:
        response += f"+{xp_gain} XP\n\n"
    if not is_correct:
        response += "💡 想看讲解？说「帮帮我」或者「不懂」，我会给你完整思路+B站视频。\n\n"

    # 答错时不再自动堆砌 CoT/视频/变式题（会淹没聊天窗），
    # 让用户在需要时说「帮帮我」主动触发 handle_help（那里有完整的思维链+视频）

    add_record(
        db,
        student_id=student_id,
        level_id=level_id,
        phase=phase,
        action_type="answer_question" if phase != "boss" else "boss_question",
        kp=kp or "",
        question_id=current_q.get("id"),
        is_correct=is_correct,
        xp_gain=xp_gain,
        is_boss=(phase == "boss")
    )

    questions.pop(0)

    if not questions:
        progress = db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == level_id
        ).first()

        recent_records = db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.level_id == level_id,
            StudyRecord.phase == phase,
            StudyRecord.action_type.in_(["answer_question", "boss_question"])
        ).order_by(StudyRecord.created_at.desc()).limit(3).all()

        correct_count = sum(1 for r in recent_records if r.is_correct)

        if correct_count >= 2:
            if phase == "practice":
                complete = agents["game_master"].complete_phase(student_id, level_id, "practice")
                response += f"🎉 练习完成！3道题答对{correct_count}道，获得{complete.get('xp_earned', 0)}经验值！\n"
                response += "现在可以挑战Boss了！说「挑战Boss」开始Boss战。"
            elif phase == "boss":
                complete = agents["game_master"].complete_phase(student_id, level_id, "boss")
                response += f"🏆 Boss挑战成功！获得{complete.get('xp_earned', 0)}经验值和{complete.get('gems_earned', 0)}宝石！\n"
                if complete.get("leveled_up"):
                    response += "🎊 升级了！\n"
                response += "恭喜通关！可以进入下一关了，说「继续」查看下一步。"
            _current_questions.pop(student_id, None)
        else:
            if phase == "boss":
                # Boss 失败：引导学生回练阶段
                try:
                    agents["game_master"].start_phase(student_id, level_id, "practice")
                except Exception:
                    pass
                response += f"🐉 Boss战未能通过（答对{correct_count}/3道）。\n"
                response += "不要气馁！建议回到练习阶段再巩固一下，准备好了再来挑战！说「开始练习」重新练。\n"
                response += "或者直接在页面点击「回去练习」按钮。"
            else:
                response += f"3道题答对{correct_count}道，需要加油哦！再练一轮吧，说「开始练习」重新开始。"
            _current_questions.pop(student_id, None)
    else:
        next_q = questions[0]
        idx = 4 - len(questions)
        response += f"第{idx}题：{next_q['question']}\n"
        if next_q.get("options"):
            response += _render_options(next_q["options"])

    # 优先给"下一题"挂按钮；如果没有下一题（比如刚生成的变式题），给变式题挂
    interactive = None
    remaining = _current_questions.get(student_id) or []
    if remaining:
        interactive = _build_interactive(remaining[0])

    return {"response": response, "phase": phase, "interactive": interactive}


def handle_boss(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    level_id = state.get("level_id")
    kp = state.get("kp")
    agents = _get_agents(db)

    if not level_id or not kp:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            level_id = current["level_id"]
            kp = current["kp"]
        else:
            return {"response": "请先进入一个关卡。"}

    progress = db.query(LevelProgress).filter(
        LevelProgress.student_id == student_id,
        LevelProgress.level_id == level_id
    ).first()

    if not progress or not progress.practice_completed:
        return {"response": "请先完成练习阶段才能挑战Boss！"}

    emit_trace("游戏主持人", "⚔️", "切换到 Boss 战", "更新阶段为 Boss 挑战")
    result = agents["game_master"].start_phase(student_id, level_id, "boss")
    if not result.get("success"):
        return {"response": result.get("error", "进入Boss战失败")}

    emit_trace("出题官", "🐉", "抽 Boss 题", f"从题库按「{kp}」抽 3 道高难度题")
    questions = get_boss_questions(db, kp, count=3) if kp else []
    _current_questions[student_id] = questions

    if not questions:
        return {"response": "该知识点暂时没有 Boss 题，试试其它关。", "phase": "boss"}

    total = len(questions)
    first_q = questions[0]
    response = f"⚔️ Boss 挑战开始！共 {total} 招，一次一招！\n\n"
    response += f"Boss第1招：{first_q['question']}\n"
    if first_q.get("options"):
        response += _render_options(first_q["options"])
    response += "\n👇 点选项迎战！"

    interactive = _build_interactive(first_q)
    return {"response": response, "phase": "boss", "interactive": interactive}


def handle_help(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    message = state["message"]
    kp = state.get("kp")
    level_id = state.get("level_id")
    phase = state.get("phase")
    agents = _get_agents(db)

    if not kp:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            kp = current["kp"]

    help_content = ""
    if kp:
        emit_trace("辅导员", "🧩", "思维链讲解", f"围绕「{kp}」一步步拆解思路")
        messages = [
            {"role": "system", "content": "你是一位耐心的Python编程老师，善于用通俗易懂的方式讲解知识点，会用思维链的方式一步步引导学生理解。"},
            {"role": "user", "content": f"学生在学习「{kp}」时遇到困难，问题是：{message}\n请给出详细的思维链讲解，从基础概念开始，一步步推导，最后给出示例。语言要亲切鼓励。"}
        ]
        help_content = client.chat(messages, temperature=0.6)
    else:
        help_content = "你好！请问有什么具体问题吗？你可以问我关于Python编程的任何问题，我会耐心为你解答！"

    if kp:
        emit_trace("推荐官", "🎥", "配套视频推荐", f"检索「{kp}」相关讲解视频")
    videos = get_recommended_videos(kp, count=2, db=db) if kp else []
    response = f"💡 没关系，我们一起来看看！\n\n{help_content}\n\n"
    if videos:
        response += "\n---\n\n🎥 **推荐讲解视频**（B 站教学视频库）：\n"
        for i, v in enumerate(videos, 1):
            title = v.get('title', '')
            duration = v.get('duration', '')
            url = v.get('url', '')
            if url:
                response += f"{i}. [{title}]({url}) · {duration}\n"
            else:
                response += f"{i}. {title} · {duration}\n"
    response += "\n理解了吗？可以继续做题或者告诉我「继续」回到当前进度。"

    return {"response": response}


def handle_free_question(state: TutorState) -> Dict[str, Any]:
    message = state["message"]
    db = state["db_session"]
    student_id = state["student_id"]
    kp = state.get("kp")
    agents = _get_agents(db)

    # D1: 优先尝试 RAG 检索教材内容
    emit_trace("辅导员", "📖", "RAG 教材检索", "向量语义匹配教材相关段落")
    from rag.retriever import rag_answer, retrieve
    answer = None
    try:
        hits = retrieve(message, top_k=3)
        if hits:
            emit_trace("RAG 引擎", "✓", "找到教材依据", f"匹配到 {len(hits)} 段教材内容，相似度 {hits[0].get('score', 0):.2f}")
        else:
            emit_trace("RAG 引擎", "⚠", "教材无匹配", "回退到纯 LLM 回答")
        emit_trace("辅导员", "💬", "组织回答", "结合教材内容生成完整回答")
        answer = rag_answer(client, message)
    except Exception as rag_err:
        # 打印真实异常到后端日志，方便排查
        import traceback
        print(f"[free_question] RAG 失败，回退到纯 LLM: {type(rag_err).__name__}: {rag_err}")
        traceback.print_exc()
        emit_trace("辅导员", "⚠", "RAG 不可用", f"改用纯 LLM 回答（{type(rag_err).__name__}）")
        messages = [
            {"role": "system", "content": "你是一位亲切友好的Python编程辅导员，擅长回答学生的编程问题。回答要清晰易懂，适合初学者，多举例子。如果涉及代码，给出可运行的示例。语气要鼓励积极。"},
            {"role": "user", "content": message}
        ]
        answer = client.chat(messages, temperature=0.7)

    # 用 LLM 从固定 kp 列表分类问题主题，再推荐视频。
    # 这样保证视频跟"问题本身"相关，而不是跟"当前关卡"相关。
    if answer:
        classified_kp = kp  # 默认回退到当前关卡 kp
        try:
            from knowledge.graph import KNOWNLEDGE_GRAPH
            all_kps = list(KNOWNLEDGE_GRAPH.keys())
            classify_prompt = f"""从以下 Python 知识点列表中，选出**用户问题**最相关的一个（只回复知识点名称，不要其他文字）。
知识点列表：{', '.join(all_kps)}

如果问题不属于任何知识点或过于宽泛，回复"无"。"""
            emit_trace("推荐官", "🎯", "定位问题知识点", "从固定知识点列表中选出问题的主题")
            cls_msgs = [
                {"role": "system", "content": classify_prompt},
                {"role": "user", "content": message},
            ]
            llm_kp = client.chat(cls_msgs, temperature=0.1).strip()
            if llm_kp in all_kps:
                classified_kp = llm_kp
        except Exception:
            pass

        if classified_kp:
            emit_trace("推荐官", "🎥", "配套视频", f"从视频库找「{classified_kp}」相关讲解")
            try:
                videos = agents["recommender"].recommend_videos(classified_kp, count=2, student_id=student_id)
                if videos:
                    answer += "\n\n---\n\n🎥 **相关视频推荐**（来自 B 站教学视频库）：\n"
                    for i, v in enumerate(videos[:2], 1):
                        title = v.get('title', '')
                        duration = v.get('duration', '')
                        url = v.get('url', '')
                        if url:
                            answer += f"{i}. [{title}]({url}) · {duration}\n"
                        else:
                            answer += f"{i}. {title} · {duration}\n"
            except Exception as e:
                print(f"[free_question] 视频推荐失败: {e}")

    return {"response": answer or "（无法生成回答，请稍后重试）"}


def handle_chitchat(state: TutorState) -> Dict[str, Any]:
    message = state["message"]

    messages = [
        {"role": "system", "content": "你是一个游戏化学习平台里的可爱辅导员，语气活泼亲切，会用emoji，经常鼓励学生。回复要简短自然。"},
        {"role": "user", "content": message}
    ]
    reply = client.chat(messages, temperature=0.9)

    return {"response": reply}


def handle_auto_quiz(state: TutorState) -> Dict[str, Any]:
    """C1: 对话式自动出题 — 学生说「考考我」「自测一下」时触发"""
    db = state["db_session"]
    student_id = state["student_id"]
    message = state["message"]
    kp = state.get("kp")
    agents = _get_agents(db)

    # 如果有当前关卡 KP 就用它，否则从画像里找最薄弱的知识点
    target_kp = kp
    if not target_kp:
        emit_trace("画像官", "🧠", "查询薄弱点", "从学生画像中找出最需要练习的知识点")
        from models import Profile
        from knowledge.profile_store import deserialize_list
        profile = db.query(Profile).filter(Profile.student_id == student_id).first()
        if profile:
            weak_kps = deserialize_list(profile.weak_kps)
            if weak_kps:
                target_kp = weak_kps[0]

    if not target_kp:
        # 随便找一个入门 KP
        first_level = db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
        target_kp = first_level.knowledge_point if first_level else None

    if not target_kp:
        return {"response": "暂时没有可用的知识点题库哦，先完成入学诊断吧！"}

    emit_trace("出题官", "📝", "抽题", f"从题库按「{target_kp}」抽 1 道题（难度按画像自适应）")
    question = agents["quiz_master"].get_questions(target_kp, count=1, q_type="practice", student_id=student_id)
    if not question:
        return {"response": f"关于「{target_kp}」的题目还没准备好，试试其他知识点吧！"}

    q = question[0]
    _current_questions[student_id] = [q]

    response = f"🎯 来，考你一道「{target_kp}」的题：\n\n"
    response += f"{q['question']}\n"
    if q.get("options"):
        response += _render_options(q["options"])
    response += "\n请作答！"

    return {"response": response, "kp": target_kp, "phase": "practice", "interactive": _build_interactive(q)}


def handle_complete_learn(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    level_id = state.get("level_id")
    agents = _get_agents(db)

    if not level_id:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            level_id = current["level_id"]
        else:
            return {"response": "请先进入一个关卡学习。"}

    emit_trace("游戏主持人", "✅", "完成学阶段", "更新进度并进入练习阶段")
    result = agents["game_master"].complete_phase(student_id, level_id, "learn")
    if not result.get("success"):
        return {"response": result.get("error", "操作失败")}

    xp = result.get("xp_earned", 10)
    response = f"✅ 学习阶段完成！获得{xp}经验值！\n\n"
    response += "现在进入练习阶段，准备好了吗？说「开始练习」开始做题！"

    return {"response": response, "phase": "practice"}


def handle_complete_practice(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    level_id = state.get("level_id")
    agents = _get_agents(db)

    if not level_id:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            level_id = current["level_id"]

    emit_trace("游戏主持人", "✅", "完成练习阶段", "更新进度并解锁 Boss 战")
    result = agents["game_master"].complete_phase(student_id, level_id, "practice")
    if not result.get("success"):
        return {"response": result.get("error", "操作失败")}

    xp = result.get("xp_earned", 20)
    response = f"✅ 练习阶段完成！获得{xp}经验值！\n\n"
    response += "现在可以挑战Boss了！说「挑战Boss」开始最终考验！"

    return {"response": response, "phase": "boss"}


def handle_view_map(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    agents = _get_agents(db)

    emit_trace("游戏主持人", "🗺️", "读取地图状态", "查询所有关卡的解锁/进行/完成状态")
    map_state = agents["game_master"].get_map_state(student_id)
    response = "🗺️ 学习地图\n\n"

    status_emoji = {
        "locked": "🔒",
        "learn": "📖",
        "practice": "✏️",
        "boss": "⚔️",
        "completed": "✅"
    }

    for level in map_state:
        emoji = status_emoji.get(level["status"], "❓")
        boss_mark = " 👑" if level.get("is_boss_level") else ""
        current_mark = " 📍" if level["status"] in ["learn", "practice", "boss"] else ""
        response += f"{emoji} {level['order']}. {level['emoji']} {level['name']}{boss_mark}{current_mark}\n"
        if level["status"] != "locked":
            response += f"   知识点：{level['kp']}\n"

    response += "\n想进入哪一关？告诉我「进入第X关」即可！"

    return {"response": response}


def handle_view_report(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    agents = _get_agents(db)

    emit_trace("画像官", "📊", "汇总学习数据", "统计做题、通关、掌握度、本周对比")
    result = agents["profiler"].generate_learning_report(student_id)
    if not result.get("success"):
        return {"response": result.get("error", "生成报告失败")}

    stats = result["stats"]
    badges = result["badges"]["earned"]
    kp_mastery = result["kp_mastery"][:5]
    weekly = result.get("weekly_comparison", {})
    learning_style = result.get("learning_style", "balanced")

    style_labels = {"visual": "👀 视觉型", "kinesthetic": "💪 动手型", "reading": "📖 阅读型", "balanced": "⚖️ 均衡型"}

    response = "📊 学习报告\n\n"
    response += f"🏅 等级：Lv.{stats['student_level']}  |  {style_labels.get(learning_style, learning_style)}\n"
    response += f"💎 宝石：{stats['gems']}  |  🎯 正确率：{stats['accuracy']}%\n"
    response += f"📚 已通关：{stats['completed_levels']}关  |  🐉 Boss：{stats['total_bosses']}个\n"
    response += f"✏️ 总做题：{stats['total_problems']}道  |  🔥 连续{stats['current_streak']}天\n\n"

    # D2: 纵向对比
    if weekly:
        response += "📈 **本周 vs 上周**\n"
        acc_change = weekly.get("accuracy_change", 0)
        arrow = "↑" if acc_change > 0 else "↓" if acc_change < 0 else "→"
        response += f"  正确率：{weekly.get('this_week_accuracy', 0)}% {arrow} {abs(acc_change)}% (上周 {weekly.get('last_week_accuracy', 0)}%)\n"
        response += f"  做题量：{weekly.get('this_week_total', 0)}题 (上周 {weekly.get('last_week_total', 0)}题)\n"
        if weekly.get("this_week_bosses", 0) > 0:
            response += f"  击败Boss：{weekly['this_week_bosses']}个\n"
        if weekly.get("this_week_levels", 0) > 0:
            response += f"  通关：{weekly['this_week_levels']}关\n"
        if weekly.get("new_mastered_kps"):
            response += f"  ✅ 新掌握：{', '.join(weekly['new_mastered_kps'])}\n"
        response += "\n"

    if badges:
        response += "🎖️ 已获徽章：\n"
        for b in badges:
            response += f"{b['emoji']} {b['name']} - {b['description']}\n"
        response += "\n"

    if kp_mastery:
        response += "📈 知识点掌握度：\n"
        for k in kp_mastery:
            bar = "█" * int(k["mastery"] // 10) + "░" * (10 - int(k["mastery"] // 10))
            response += f"{k['kp'][:10]:<10} {bar} {k['mastery']}%\n"

    # C4: 附上周路径调整建议
    try:
        weekly = agents["planner"].generate_weekly_path(student_id)
        if weekly.get("week_adjustments"):
            response += "\n📋 **本周学习建议**：\n"
            for adj in weekly["week_adjustments"]:
                if adj.get("type") == "weak_kp_detected":
                    response += f"  ⚠️ 「{adj['kp']}」需要加强练习\n"
                elif adj.get("type") == "next_level":
                    lvl = adj.get("level", {})
                    response += f"  ➡️ 下一关：{lvl.get('name', '')}\n"
        weak_kps = weekly.get("weak_kps", [])
        if weak_kps:
            response += f"\n💪 继续加油攻克薄弱点：{', '.join(weak_kps[:3])}\n"
    except Exception:
        pass  # 路径调整失败不影响报告展示

    return {"response": response}


def handle_continue(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    level_id = state.get("level_id")
    phase = state.get("phase")
    agents = _get_agents(db)

    if not phase:
        current = agents["game_master"].get_current_level(student_id)
        if current:
            level_id = current["level_id"]
            phase = current["phase"]
            kp = current["kp"]
        else:
            next_level = agents["planner"].get_next_level(student_id, None)
            if next_level:
                return handle_enter_level({**state, "message": f"进入第{next_level.get('level_id')}关"})
            return {"response": "欢迎回来！说「查看地图」看看你的进度，或「开始学习」从头开始！"}
    else:
        kp = state.get("kp")

    if phase == "learn":
        return {"response": "当前在学习阶段，认真看完知识点讲解后告诉我「完成学习」进入练习吧！"}
    elif phase == "practice":
        return handle_start_practice(state)
    elif phase == "boss":
        return handle_boss(state)
    elif phase == "completed":
        next_level = agents["planner"].get_next_level(student_id, level_id)
        if next_level:
            return handle_enter_level({**state, "message": f"进入关卡{next_level['level_id']}"})
        return {"response": "🎉 恭喜你已经通关所有关卡！你太棒了！说「查看报告」看看你的成就。"}
    else:
        return handle_view_map(state)


def save_record(state: TutorState) -> Dict[str, Any]:
    db = state["db_session"]
    student_id = state["student_id"]
    intent = state.get("intent", "")
    message = state.get("message", "")
    level_id = state.get("level_id")
    phase = state.get("phase")
    kp = state.get("kp")

    # 透传一个 state 字段满足 LangGraph 严格模式（0.2.x 之后 node 返回空 dict 会报错）
    _pass = {"intent": intent}

    if intent in ["答题"]:
        return _pass

    record = StudyRecord(
        student_id=student_id,
        level_id=level_id,
        phase=phase,
        action_type=intent,
        kp=kp,
        detail=f"用户消息: {message[:100]}",
        created_at=datetime.utcnow()
    )
    db.add(record)
    db.commit()

    return _pass


def route_by_intent(state: TutorState) -> str:
    intent = state.get("intent", "闲聊")
    return INTENT_NODE_MAP.get(intent, "handle_chitchat")


def build_tutor_graph():
    workflow = StateGraph(TutorState)

    workflow.add_node("load_context", load_context)
    workflow.add_node("recognize_intent", recognize_intent)
    workflow.add_node("handle_enter_level", handle_enter_level)
    workflow.add_node("handle_start_practice", handle_start_practice)
    workflow.add_node("handle_answer", handle_answer)
    workflow.add_node("handle_boss", handle_boss)
    workflow.add_node("handle_help", handle_help)
    workflow.add_node("handle_free_question", handle_free_question)
    workflow.add_node("handle_chitchat", handle_chitchat)
    workflow.add_node("handle_complete_learn", handle_complete_learn)
    workflow.add_node("handle_complete_practice", handle_complete_practice)
    workflow.add_node("handle_view_map", handle_view_map)
    workflow.add_node("handle_view_report", handle_view_report)
    workflow.add_node("handle_continue", handle_continue)
    workflow.add_node("handle_auto_quiz", handle_auto_quiz)
    workflow.add_node("save_record", save_record)

    workflow.set_entry_point("load_context")
    workflow.add_edge("load_context", "recognize_intent")

    workflow.add_conditional_edges(
        "recognize_intent",
        route_by_intent,
        {
            "handle_enter_level": "handle_enter_level",
            "handle_start_practice": "handle_start_practice",
            "handle_answer": "handle_answer",
            "handle_boss": "handle_boss",
            "handle_help": "handle_help",
            "handle_free_question": "handle_free_question",
            "handle_chitchat": "handle_chitchat",
            "handle_complete_learn": "handle_complete_learn",
            "handle_complete_practice": "handle_complete_practice",
            "handle_view_map": "handle_view_map",
            "handle_view_report": "handle_view_report",
            "handle_continue": "handle_continue",
            "handle_auto_quiz": "handle_auto_quiz",
        }
    )

    handler_nodes = [
        "handle_enter_level", "handle_start_practice", "handle_answer",
        "handle_boss", "handle_help", "handle_free_question", "handle_chitchat",
        "handle_complete_learn", "handle_complete_practice", "handle_view_map",
        "handle_view_report", "handle_continue", "handle_auto_quiz"
    ]
    for node in handler_nodes:
        workflow.add_edge(node, "save_record")

    workflow.add_edge("save_record", END)

    # SqliteCheckpointer: 持久化会话状态
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
        checkpointer = SqliteSaver.from_conn_string(os.path.join("data", "sessions.db"))
        return workflow.compile(checkpointer=checkpointer)
    except ImportError:
        return workflow.compile()


graph = build_tutor_graph()


async def process_message(student_id: int, message: str, db_session) -> Dict[str, Any]:
    initial_state: TutorState = {
        "student_id": student_id,
        "message": message,
        "context": {},
        "intent": "",
        "response": "",
        "level_id": None,
        "phase": None,
        "kp": None,
        "db_session": db_session,
        "interactive": None,
    }

    result = await graph.ainvoke(initial_state)
    return {
        "response": result.get("response", "抱歉，我没有理解你的意思。"),
        "interactive": result.get("interactive"),
    }