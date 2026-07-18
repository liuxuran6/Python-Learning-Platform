"""
knowledge/graph.py — Python 知识图谱访问层

支持两种后端：
  - "dict"：内存字典（零依赖，dev 模式默认）
  - "neo4j"：Neo4j 图数据库（生产模式，需配置 NEO4J_URI 等环境变量）

通过 config.GRAPH_BACKEND 切换，所有调用方无需修改。
"""
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod


# ── 原始数据（字典后端 + Neo4j 初始化共用）──────────────────────

KNOWNLEDGE_GRAPH: Dict[str, Dict[str, Any]] = {
    "Python入门": {
        "prereq": [],
        "next": ["变量"],
        "difficulty": "入门",
        "kp_type": "概念",
        "exam_frequency": "高",
        "description": "编程基本概念、Python运行环境、第一个程序",
        "related": ["数据类型"]
    },
    "变量": {
        "prereq": ["Python入门"],
        "next": ["数据类型"],
        "difficulty": "入门",
        "kp_type": "概念",
        "exam_frequency": "高",
        "description": "变量定义、命名规则、赋值操作、基本数据类型概念",
        "related": ["循环基础", "条件语句"]
    },
    "数据类型": {
        "prereq": ["变量"],
        "next": ["字符串与切片"],
        "difficulty": "入门",
        "kp_type": "概念",
        "exam_frequency": "高",
        "description": "整数、浮点数、字符串、布尔值、类型转换、type()函数",
        "related": ["列表与字典", "条件语句", "循环基础", "函数入门"]
    },
    "字符串与切片": {
        "prereq": ["数据类型"],
        "next": ["条件语句"],
        "difficulty": "入门",
        "kp_type": "语法",
        "exam_frequency": "高",
        "description": "字符串方法、f-string格式化、索引与切片操作",
        "related": ["列表与字典", "条件语句"]
    },
    "条件语句": {
        "prereq": ["字符串与切片"],
        "next": ["循环基础"],
        "difficulty": "入门",
        "kp_type": "语法",
        "exam_frequency": "高",
        "description": "if/elif/else结构、比较运算符、逻辑运算符、条件嵌套",
        "related": ["循环基础", "函数入门"]
    },
    "循环基础": {
        "prereq": ["条件语句"],
        "next": ["循环进阶"],
        "difficulty": "入门",
        "kp_type": "语法",
        "exam_frequency": "高",
        "description": "for循环遍历序列、range()函数、while循环基础",
        "related": ["列表与字典", "字符串与切片"]
    },
    "循环进阶": {
        "prereq": ["循环基础"],
        "next": ["函数入门"],
        "difficulty": "基础",
        "kp_type": "语法",
        "exam_frequency": "中",
        "description": "break/continue控制、循环嵌套、列表推导式入门",
        "related": ["列表与字典", "函数入门", "字符串与切片"]
    },
    "函数入门": {
        "prereq": ["循环进阶"],
        "next": ["列表与字典"],
        "difficulty": "基础",
        "kp_type": "语法",
        "exam_frequency": "高",
        "description": "def定义函数、参数传递、返回值、作用域基础",
        "related": ["面向对象基础", "异常处理", "模块与包", "列表与字典"]
    },
    "列表与字典": {
        "prereq": ["函数入门"],
        "next": ["文件IO"],
        "difficulty": "基础",
        "kp_type": "语法",
        "exam_frequency": "高",
        "description": "列表操作（增删改查排序）、字典操作（键值对）、元组与集合",
        "related": ["面向对象基础"]
    },
    "文件IO": {
        "prereq": ["列表与字典"],
        "next": ["异常处理"],
        "difficulty": "基础",
        "kp_type": "实战",
        "exam_frequency": "中",
        "description": "open()读写文件、with语句、文件路径Path操作",
        "related": ["异常处理", "字符串与切片", "列表与字典"]
    },
    "异常处理": {
        "prereq": ["文件IO"],
        "next": ["模块与包"],
        "difficulty": "基础",
        "kp_type": "实战",
        "exam_frequency": "中",
        "description": "try/except/finally、常见异常类型、自定义异常",
        "related": ["面向对象基础", "模块与包"]
    },
    "模块与包": {
        "prereq": ["异常处理"],
        "next": ["面向对象基础"],
        "difficulty": "进阶",
        "kp_type": "实战",
        "exam_frequency": "中",
        "description": "import导入模块、pip安装第三方包、创建自己的模块",
        "related": ["面向对象基础"]
    },
    "面向对象基础": {
        "prereq": ["模块与包"],
        "next": [],
        "difficulty": "进阶",
        "kp_type": "概念",
        "exam_frequency": "中",
        "description": "类与对象、__init__构造方法、继承与多态、属性与方法"
    }
}


# ── 子知识点（Ontology 细分，仅用于图谱展示，不承载题库/关卡）────

SUB_KNOWLEDGE_POINTS: Dict[str, Dict[str, Any]] = {
    # Python入门
    "编程概念": {"parent": "Python入门", "difficulty": "入门", "kp_type": "概念", "description": "什么是编程、指令的执行"},
    "Python简介": {"parent": "Python入门", "difficulty": "入门", "kp_type": "概念", "description": "Python 语言的起源与特点"},
    "hello world": {"parent": "Python入门", "difficulty": "入门", "kp_type": "语法", "description": "print函数与第一个程序"},
    # 变量
    "变量赋值": {"parent": "变量", "difficulty": "入门", "kp_type": "语法", "description": "= 号赋值、多次赋值"},
    "命名规则": {"parent": "变量", "difficulty": "入门", "kp_type": "概念", "description": "标识符规则、关键字"},
    "多重赋值": {"parent": "变量", "difficulty": "入门", "kp_type": "语法", "description": "a, b = 1, 2、链式赋值"},
    # 数据类型
    "整数与浮点": {"parent": "数据类型", "difficulty": "入门", "kp_type": "概念", "description": "int、float 的表示与运算"},
    "布尔值": {"parent": "数据类型", "difficulty": "入门", "kp_type": "概念", "description": "True/False、真值判定"},
    "类型转换": {"parent": "数据类型", "difficulty": "入门", "kp_type": "语法", "description": "int()、str()、float() 等"},
    "type函数": {"parent": "数据类型", "difficulty": "入门", "kp_type": "语法", "description": "type()、isinstance() 检查类型"},
    # 字符串与切片
    "字符串定义": {"parent": "字符串与切片", "difficulty": "入门", "kp_type": "语法", "description": "单/双/三引号、转义字符"},
    "字符串方法": {"parent": "字符串与切片", "difficulty": "入门", "kp_type": "语法", "description": "upper/lower/split/strip 等"},
    "f-string": {"parent": "字符串与切片", "difficulty": "入门", "kp_type": "语法", "description": "格式化字符串字面量"},
    "索引与切片": {"parent": "字符串与切片", "difficulty": "入门", "kp_type": "语法", "description": "s[i]、s[a:b:c] 语法"},
    # 条件语句
    "if结构": {"parent": "条件语句", "difficulty": "入门", "kp_type": "语法", "description": "if/elif/else 基本用法"},
    "比较运算符": {"parent": "条件语句", "difficulty": "入门", "kp_type": "语法", "description": "== != < > <= >="},
    "逻辑运算符": {"parent": "条件语句", "difficulty": "入门", "kp_type": "语法", "description": "and、or、not"},
    "条件嵌套": {"parent": "条件语句", "difficulty": "基础", "kp_type": "语法", "description": "多层 if 嵌套与简化"},
    # 循环基础
    "for循环": {"parent": "循环基础", "difficulty": "入门", "kp_type": "语法", "description": "遍历可迭代对象"},
    "range函数": {"parent": "循环基础", "difficulty": "入门", "kp_type": "语法", "description": "range(start, stop, step)"},
    "while循环": {"parent": "循环基础", "difficulty": "入门", "kp_type": "语法", "description": "条件循环、无限循环控制"},
    # 循环进阶
    "break与continue": {"parent": "循环进阶", "difficulty": "基础", "kp_type": "语法", "description": "跳出与跳过当前迭代"},
    "循环嵌套": {"parent": "循环进阶", "difficulty": "基础", "kp_type": "语法", "description": "多层 for/while 嵌套"},
    "列表推导式": {"parent": "循环进阶", "difficulty": "基础", "kp_type": "语法", "description": "[expr for x in iter if cond]"},
    # 函数入门
    "def定义": {"parent": "函数入门", "difficulty": "基础", "kp_type": "语法", "description": "def 关键字、函数体"},
    "参数与返回值": {"parent": "函数入门", "difficulty": "基础", "kp_type": "语法", "description": "位置参数、return 语句"},
    "默认参数": {"parent": "函数入门", "difficulty": "基础", "kp_type": "语法", "description": "def f(x=10)、常见陷阱"},
    "可变参数": {"parent": "函数入门", "difficulty": "基础", "kp_type": "语法", "description": "*args、**kwargs"},
    "作用域": {"parent": "函数入门", "difficulty": "基础", "kp_type": "概念", "description": "LEGB 规则、global/nonlocal"},
    # 列表与字典
    "列表操作": {"parent": "列表与字典", "difficulty": "基础", "kp_type": "语法", "description": "append/pop/sort/reverse"},
    "列表切片": {"parent": "列表与字典", "difficulty": "基础", "kp_type": "语法", "description": "l[a:b:c]、切片赋值"},
    "元组": {"parent": "列表与字典", "difficulty": "基础", "kp_type": "概念", "description": "不可变序列、tuple 拆包"},
    "字典操作": {"parent": "列表与字典", "difficulty": "基础", "kp_type": "语法", "description": "键值对、get/items/keys"},
    "集合": {"parent": "列表与字典", "difficulty": "基础", "kp_type": "概念", "description": "set 去重、集合运算"},
    # 文件IO
    "open读写": {"parent": "文件IO", "difficulty": "基础", "kp_type": "实战", "description": "open()、read/write 模式"},
    "with语句": {"parent": "文件IO", "difficulty": "基础", "kp_type": "语法", "description": "上下文管理、自动关闭"},
    "路径Path": {"parent": "文件IO", "difficulty": "基础", "kp_type": "实战", "description": "pathlib.Path 操作"},
    # 异常处理
    "try except": {"parent": "异常处理", "difficulty": "基础", "kp_type": "语法", "description": "try/except 基础结构"},
    "finally": {"parent": "异常处理", "difficulty": "基础", "kp_type": "语法", "description": "finally 保证执行、else 分支"},
    "异常类型": {"parent": "异常处理", "difficulty": "基础", "kp_type": "概念", "description": "ValueError、TypeError 等常见异常"},
    "自定义异常": {"parent": "异常处理", "difficulty": "进阶", "kp_type": "实战", "description": "继承 Exception 定义异常类"},
    # 模块与包
    "import导入": {"parent": "模块与包", "difficulty": "进阶", "kp_type": "语法", "description": "import、from ... import"},
    "pip安装": {"parent": "模块与包", "difficulty": "进阶", "kp_type": "实战", "description": "pip 包管理、venv 环境"},
    "自定义模块": {"parent": "模块与包", "difficulty": "进阶", "kp_type": "实战", "description": "写 .py 文件、__init__.py"},
    # 面向对象基础
    "类与对象": {"parent": "面向对象基础", "difficulty": "进阶", "kp_type": "概念", "description": "class 定义、实例化"},
    "__init__": {"parent": "面向对象基础", "difficulty": "进阶", "kp_type": "语法", "description": "构造方法、self 参数"},
    "继承": {"parent": "面向对象基础", "difficulty": "进阶", "kp_type": "概念", "description": "子类继承父类、super()"},
    "多态": {"parent": "面向对象基础", "difficulty": "进阶", "kp_type": "概念", "description": "重写方法、鸭子类型"},
    "属性方法": {"parent": "面向对象基础", "difficulty": "进阶", "kp_type": "语法", "description": "实例属性、类属性、方法"},
}


# 子知识点之间的横向关联（跨父节点的知识迁移）
SUB_RELATED_EDGES = [
    # 循环 <-> 列表/字符串（真实教学中最常见的组合）
    ("for循环", "列表操作"),
    ("for循环", "字符串方法"),
    ("range函数", "列表推导式"),
    ("列表推导式", "列表操作"),
    ("列表推导式", "for循环"),
    # 切片语法通用
    ("索引与切片", "列表切片"),
    # 条件与循环
    ("比较运算符", "while循环"),
    ("逻辑运算符", "if结构"),
    # 函数与列表/字典
    ("参数与返回值", "列表操作"),
    ("参数与返回值", "字典操作"),
    ("可变参数", "元组"),
    ("可变参数", "字典操作"),
    # 面向对象 <-> 字典/异常
    ("__init__", "属性方法"),
    ("继承", "多态"),
    ("自定义异常", "继承"),
    ("属性方法", "字典操作"),
    # 文件 <-> 异常/字符串
    ("open读写", "try except"),
    ("open读写", "字符串方法"),
    ("with语句", "open读写"),
    # 类型 <-> 类型转换
    ("整数与浮点", "类型转换"),
    ("布尔值", "if结构"),
    ("type函数", "类型转换"),
]

# 每个大知识点内部的子节点顺序（NEXT_OF 主干链）
SUB_NEXT_CHAINS = [
    ["编程概念", "Python简介", "hello world"],
    ["变量赋值", "命名规则", "多重赋值"],
    ["整数与浮点", "布尔值", "类型转换", "type函数"],
    ["字符串定义", "字符串方法", "f-string", "索引与切片"],
    ["比较运算符", "if结构", "逻辑运算符", "条件嵌套"],
    ["for循环", "range函数", "while循环"],
    ["break与continue", "循环嵌套", "列表推导式"],
    ["def定义", "参数与返回值", "默认参数", "可变参数", "作用域"],
    ["列表操作", "列表切片", "元组", "字典操作", "集合"],
    ["open读写", "with语句", "路径Path"],
    ["try except", "异常类型", "finally", "自定义异常"],
    ["import导入", "自定义模块", "pip安装"],
    ["类与对象", "__init__", "属性方法", "继承", "多态"],
]


# ── Repository 接口 ─────────────────────────────────────────

class BaseGraphRepository(ABC):
    """知识图谱访问接口"""

    @abstractmethod
    def get_prerequisites(self, kp: str) -> List[str]: ...

    @abstractmethod
    def get_next_kps(self, kp: str) -> List[str]: ...

    @abstractmethod
    def get_kp_difficulty(self, kp: str) -> str: ...

    @abstractmethod
    def get_kp_type(self, kp: str) -> str: ...

    @abstractmethod
    def get_kp_exam_frequency(self, kp: str) -> str: ...

    @abstractmethod
    def get_kp_description(self, kp: str) -> str: ...

    @abstractmethod
    def get_kp_metadata(self, kp: str) -> Dict[str, Any]: ...

    @abstractmethod
    def get_all_kps(self) -> List[str]: ...

    @abstractmethod
    def get_kp_count(self) -> int: ...

    # ── 派生方法（默认实现）─────────────────────

    def get_next_kp(self, kp: str) -> str:
        next_kps = self.get_next_kps(kp)
        return next_kps[0] if next_kps else ""

    def get_successors(self, kp: str) -> List[str]:
        return self.get_next_kps(kp)

    def get_related_kps(self, kp: str) -> List[str]:
        return self.get_prerequisites(kp) + self.get_next_kps(kp)

    def get_first_kp(self) -> str:
        for kp in self._data:
            if not self._data[kp].get("prereq"):
                return kp
        return ""

    def get_kp_order(self) -> List[str]:
        visited = set()
        order = []

        def dfs(k: str):
            if k in visited:
                return
            visited.add(k)
            for prereq in self._get(k).get("prereq", []):
                dfs(prereq)
            order.append(k)
            for next_k in self._get(k).get("next", []):
                dfs(next_k)

        first = self.get_first_kp()
        if first:
            dfs(first)

        for k in self._data:
            if k not in visited:
                dfs(k)

        return order


# ── Dict 实现（dev 模式默认）─────────────────────────────────

class DictGraphRepository(BaseGraphRepository):
    """内存字典后端 — 零依赖，开发模式足够用"""

    def __init__(self, data: Dict[str, Dict[str, Any]] = None):
        self._data = data or KNOWNLEDGE_GRAPH

    def _get(self, kp: str) -> Dict[str, Any]:
        return self._data.get(kp, {})

    def get_prerequisites(self, kp: str) -> List[str]:
        return self._get(kp).get("prereq", [])

    def get_next_kps(self, kp: str) -> List[str]:
        return self._get(kp).get("next", [])

    def get_kp_difficulty(self, kp: str) -> str:
        return self._get(kp).get("difficulty", "入门")

    def get_kp_type(self, kp: str) -> str:
        return self._get(kp).get("kp_type", "概念")

    def get_kp_exam_frequency(self, kp: str) -> str:
        return self._get(kp).get("exam_frequency", "中")

    def get_kp_description(self, kp: str) -> str:
        return self._get(kp).get("description", "")

    def get_kp_metadata(self, kp: str) -> Dict[str, Any]:
        node = self._get(kp)
        return {
            "kp": kp,
            "difficulty": node.get("difficulty", "入门"),
            "kp_type": node.get("kp_type", "概念"),
            "exam_frequency": node.get("exam_frequency", "中"),
            "description": node.get("description", ""),
            "prerequisites": self.get_prerequisites(kp),
            "next_steps": self.get_next_kps(kp),
        }

    def get_all_kps(self) -> List[str]:
        # 按拓扑序排列
        return self.get_kp_order()

    def get_kp_count(self) -> int:
        return len(self._data)

    def get_related_kps(self, kp: str) -> List[str]:
        """横向相关知识点：读 related 字段 + 反向查询（因数据里只在一端声明）"""
        direct = list(self._get(kp).get("related", []))
        # 反向：其它节点的 related 里指向 kp 的
        reverse = [k for k, v in self._data.items() if kp in v.get("related", [])]
        seen = set()
        result = []
        for k in direct + reverse:
            if k not in seen and k != kp:
                seen.add(k)
                result.append(k)
        return result


# ── Neo4j 实现 ──────────────────────────────────────────────

class Neo4jGraphRepository(BaseGraphRepository):
    """Neo4j 图数据库后端 — 支持 Cypher 查询"""

    def __init__(self, uri: str, user: str, password: str):
        from neo4j import GraphDatabase
        self._driver = GraphDatabase.driver(uri, auth=(user, password))
        self._driver.verify_connectivity()

    def _run(self, cypher: str, **params) -> List[Dict[str, Any]]:
        with self._driver.session(database="neo4j") as session:
            result = session.run(cypher, params)
            return [record.data() for record in result]

    def _get_node(self, kp: str) -> Optional[Dict[str, Any]]:
        rows = self._run(
            "MATCH (k:KnowledgePoint {name: $kp}) RETURN k",
            kp=kp
        )
        return rows[0]["k"] if rows else None

    def get_prerequisites(self, kp: str) -> List[str]:
        rows = self._run(
            "MATCH (k:KnowledgePoint {name: $kp})<-[:NEXT_OF]-(prereq:KnowledgePoint) RETURN prereq.name AS name",
            kp=kp
        )
        return [r["name"] for r in rows]

    def get_next_kps(self, kp: str) -> List[str]:
        rows = self._run(
            "MATCH (k:KnowledgePoint {name: $kp})-[:NEXT_OF]->(next:KnowledgePoint) RETURN next.name AS name",
            kp=kp
        )
        return [r["name"] for r in rows]

    def get_kp_difficulty(self, kp: str) -> str:
        node = self._get_node(kp)
        return node.get("difficulty", "入门") if node else "入门"

    def get_kp_type(self, kp: str) -> str:
        node = self._get_node(kp)
        return node.get("kp_type", "概念") if node else "概念"

    def get_kp_exam_frequency(self, kp: str) -> str:
        node = self._get_node(kp)
        return node.get("exam_frequency", "中") if node else "中"

    def get_kp_description(self, kp: str) -> str:
        node = self._get_node(kp)
        return node.get("description", "") if node else ""

    def get_kp_metadata(self, kp: str) -> Dict[str, Any]:
        node = self._get_node(kp)
        if not node:
            return {
                "kp": kp,
                "difficulty": "入门",
                "kp_type": "概念",
                "exam_frequency": "中",
                "description": "",
                "prerequisites": [],
                "next_steps": [],
            }
        return {
            "kp": kp,
            "difficulty": node.get("difficulty", "入门"),
            "kp_type": node.get("kp_type", "概念"),
            "exam_frequency": node.get("exam_frequency", "中"),
            "description": node.get("description", ""),
            "prerequisites": self.get_prerequisites(kp),
            "next_steps": self.get_next_kps(kp),
        }

    def get_all_kps(self) -> List[str]:
        rows = self._run(
            "MATCH (k:KnowledgePoint) RETURN k.name AS name ORDER BY k.name"
        )
        return [r["name"] for r in rows]

    def get_kp_count(self) -> int:
        rows = self._run("MATCH (k:KnowledgePoint) RETURN count(k) AS cnt")
        return rows[0]["cnt"] if rows else 0

    def get_related_kps(self, kp: str) -> List[str]:
        """横向相关知识点：通过 RELATED_TO 关系查询（无向）"""
        rows = self._run(
            "MATCH (k:KnowledgePoint {name: $kp})-[:RELATED_TO]-(other:KnowledgePoint) RETURN DISTINCT other.name AS name",
            kp=kp,
        )
        return [r["name"] for r in rows]


# ── 工厂函数 ────────────────────────────────────────────────

_repo: Optional[BaseGraphRepository] = None


def _create_repo() -> BaseGraphRepository:
    """根据 GRAPH_BACKEND 配置创建 graph repository 单例"""
    from config import settings

    backend = settings.GRAPH_BACKEND.lower()
    if backend == "neo4j":
        try:
            return Neo4jGraphRepository(
                uri=settings.NEO4J_URI,
                user=settings.NEO4J_USER,
                password=settings.NEO4J_PASSWORD,
            )
        except Exception as e:
            import sys
            print(f"[graph] Neo4j 连接失败 ({e})，回退到 dict 后端", file=sys.stderr)
            return DictGraphRepository()
    return DictGraphRepository()


def _get_repo() -> BaseGraphRepository:
    global _repo
    if _repo is None:
        _repo = _create_repo()
    return _repo


# ── 模块级函数（代理到 repository，保持向后兼容）─────────────

def get_prerequisites(kp: str) -> List[str]:
    return _get_repo().get_prerequisites(kp)


def get_successors(kp: str) -> List[str]:
    return _get_repo().get_successors(kp)


def get_next_kps(kp: str) -> List[str]:
    return _get_repo().get_next_kps(kp)


def get_next_kp(kp: str) -> str:
    return _get_repo().get_next_kp(kp)


def get_related_kps(kp: str) -> List[str]:
    return _get_repo().get_related_kps(kp)


def get_first_kp() -> str:
    return _get_repo().get_first_kp()


def get_kp_order() -> List[str]:
    return _get_repo().get_kp_order()


def get_kp_difficulty(kp: str) -> str:
    return _get_repo().get_kp_difficulty(kp)


def get_kp_type(kp: str) -> str:
    return _get_repo().get_kp_type(kp)


def get_kp_exam_frequency(kp: str) -> str:
    return _get_repo().get_kp_exam_frequency(kp)


def get_kp_description(kp: str) -> str:
    return _get_repo().get_kp_description(kp)


def get_kp_metadata(kp: str) -> Dict[str, Any]:
    return _get_repo().get_kp_metadata(kp)


def get_all_kps() -> List[str]:
    return _get_repo().get_all_kps()


def get_kp_count() -> int:
    return _get_repo().get_kp_count()
