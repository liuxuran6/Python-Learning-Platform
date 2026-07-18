'use client';

import { useState, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import { ArrowLeft, Check, X, Settings as SettingsIcon } from '@/components/Icons';
import { api, StudentData, LLMSettings, LLMUpdatePayload, EmbeddingSettings, EmbeddingUpdatePayload } from '@/lib/api';

export default function SettingsPage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [current, setCurrent] = useState<LLMSettings | null>(null);

  const [baseUrl, setBaseUrl] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('');
  const [showKey, setShowKey] = useState(false);

  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{
    success: boolean;
    response: string | null;
    latency_ms: number;
    error: string | null;
  } | null>(null);

  // ── Embedding 配置状态 ──────────
  const [embCurrent, setEmbCurrent] = useState<EmbeddingSettings | null>(null);
  const [embBaseUrl, setEmbBaseUrl] = useState('');
  const [embApiKey, setEmbApiKey] = useState('');
  const [embModel, setEmbModel] = useState('');
  const [embShowKey, setEmbShowKey] = useState(false);
  const [embSaving, setEmbSaving] = useState(false);
  const [embTesting, setEmbTesting] = useState(false);
  const [embError, setEmbError] = useState<string | null>(null);
  const [embSuccess, setEmbSuccess] = useState<string | null>(null);
  const [embTestResult, setEmbTestResult] = useState<{
    success: boolean;
    dim: number;
    latency_ms: number;
    error: string | null;
  } | null>(null);

  const initialFocusRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [studentData, llm, emb] = await Promise.all([
          api.getStudent(1),
          api.getLLMSettings(),
          api.getEmbeddingSettings().catch(() => null),
        ]);
        if (cancelled) return;
        setStudent(studentData);
        setCurrent(llm);
        setBaseUrl(llm.base_url);
        setModel(llm.model);
        setApiKey('');
        if (emb) {
          setEmbCurrent(emb);
          setEmbBaseUrl(emb.base_url);
          setEmbModel(emb.model);
          setEmbApiKey('');
        }
      } catch (err: any) {
        if (!cancelled) setError(err?.message || '加载设置失败');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!loading && initialFocusRef.current) {
      initialFocusRef.current.focus();
    }
  }, [loading]);

  const hasChanges = current
    ? baseUrl !== current.base_url || model !== current.model || apiKey.length > 0
    : false;

  const handleSave = async () => {
    if (!hasChanges || saving) return;
    setSaving(true);
    setError(null);
    setSuccess(null);

    const updates: LLMUpdatePayload = {};
    if (baseUrl !== current?.base_url) updates.base_url = baseUrl.trim();
    if (model !== current?.model) updates.model = model.trim();
    if (apiKey.trim().length > 0) updates.api_key = apiKey.trim();

    try {
      const result = await api.updateLLMSettings(updates);
      setCurrent({
        base_url: result.base_url,
        model: result.model,
        api_key_masked: result.api_key_masked,
        is_dev_mode: result.is_dev_mode,
      });
      setBaseUrl(result.base_url);
      setModel(result.model);
      setApiKey('');
      setShowKey(false);
      setSuccess(`配置已更新（${result.updated_keys.join('、')}）`);
      setTimeout(() => setSuccess(null), 4000);
    } catch (err: any) {
      setError(err?.message || '保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    if (testing) return;
    setTesting(true);
    setTestResult(null);
    try {
      const payload: { base_url?: string; api_key?: string; model?: string } = {
        base_url: baseUrl.trim() || undefined,
        model: model.trim() || undefined,
      };
      if (apiKey.trim().length > 0) {
        payload.api_key = apiKey.trim();
      }
      const result = await api.testLLMSettings(payload);
      setTestResult(result);
    } catch (err: any) {
      setTestResult({
        success: false,
        response: null,
        latency_ms: 0,
        error: err?.message || '测试请求失败',
      });
    } finally {
      setTesting(false);
    }
  };

  const handleClearKey = async () => {
    if (!confirm('确定要清除 API Key 吗？清除后将进入开发模式（本地兜底回复）。')) return;
    setSaving(true);
    setError(null);
    try {
      const result = await api.updateLLMSettings({ api_key: '' });
      setCurrent({
        base_url: result.base_url,
        model: result.model,
        api_key_masked: result.api_key_masked,
        is_dev_mode: result.is_dev_mode,
      });
      setApiKey('');
      setSuccess('API Key 已清除，进入开发模式');
      setTimeout(() => setSuccess(null), 4000);
    } catch (err: any) {
      setError(err?.message || '清除失败');
    } finally {
      setSaving(false);
    }
  };

  const handleReset = () => {
    if (current) {
      setBaseUrl(current.base_url);
      setModel(current.model);
      setApiKey('');
      setError(null);
      setSuccess(null);
    }
  };

  // ── Embedding 相关处理 ──────────
  const embHasChanges = embCurrent
    ? embBaseUrl !== embCurrent.base_url || embModel !== embCurrent.model || embApiKey.length > 0
    : false;

  const handleEmbSave = async () => {
    if (!embHasChanges || embSaving) return;
    setEmbSaving(true);
    setEmbError(null);
    setEmbSuccess(null);

    const updates: EmbeddingUpdatePayload = {};
    if (embBaseUrl !== embCurrent?.base_url) updates.base_url = embBaseUrl.trim();
    if (embModel !== embCurrent?.model) updates.model = embModel.trim();
    if (embApiKey.trim().length > 0) updates.api_key = embApiKey.trim();

    try {
      const result = await api.updateEmbeddingSettings(updates);
      setEmbCurrent({
        base_url: result.base_url,
        model: result.model,
        api_key_masked: result.api_key_masked,
        dim: result.dim,
        is_configured: result.is_configured,
      });
      setEmbBaseUrl(result.base_url);
      setEmbModel(result.model);
      setEmbApiKey('');
      setEmbShowKey(false);
      setEmbSuccess(`Embedding 配置已更新（${result.updated_keys.join('、')}）· RAG 下次问答会用新配置`);
      setTimeout(() => setEmbSuccess(null), 5000);
    } catch (err: any) {
      setEmbError(err?.message || '保存失败');
    } finally {
      setEmbSaving(false);
    }
  };

  const handleEmbTest = async () => {
    if (embTesting) return;
    setEmbTesting(true);
    setEmbTestResult(null);
    try {
      const payload: { base_url?: string; api_key?: string; model?: string } = {
        base_url: embBaseUrl.trim() || undefined,
        model: embModel.trim() || undefined,
      };
      if (embApiKey.trim().length > 0) payload.api_key = embApiKey.trim();
      const result = await api.testEmbeddingSettings(payload);
      setEmbTestResult(result);
    } catch (err: any) {
      setEmbTestResult({ success: false, dim: 0, latency_ms: 0, error: err?.message || '测试请求失败' });
    } finally {
      setEmbTesting(false);
    }
  };

  const handleEmbReset = () => {
    if (embCurrent) {
      setEmbBaseUrl(embCurrent.base_url);
      setEmbModel(embCurrent.model);
      setEmbApiKey('');
      setEmbError(null);
      setEmbSuccess(null);
    }
  };

  const handleBack = () => {
    router.push('/');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">加载设置中…</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={student?.level ?? 1}
        currentExp={student?.xp ?? 0}
        maxExp={student?.xp_to_next ?? 100}
        lives={student?.hearts ?? 5}
        streak={student?.streak_days ?? 0}
        gems={student?.gems ?? 0}
      />
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeItem="settings"
      />

      <div className="pt-16 lg:pl-64">
        <div className="p-4 md:p-8 max-w-3xl mx-auto">
          <div className="flex items-center justify-between mb-6">
            <button
              onClick={handleBack}
              className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
              <span className="text-sm font-medium">返回</span>
            </button>
            <span className="px-3 py-1.5 bg-[var(--bg-base-tertiary)] text-[var(--text-secondary)] text-sm font-semibold rounded-full flex items-center gap-1.5">
              <SettingsIcon className="w-4 h-4" />
              设置
            </span>
          </div>

          <div className="mb-6">
            <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-2">
              大模型配置
            </h1>
            <p className="text-[var(--text-secondary)] text-sm md:text-base">
              配置你自己的 LLM（兼容 OpenAI 协议的服务都行，比如讯飞星火、DeepSeek、OpenAI 等）。保存后立即生效。
            </p>
          </div>

          <div className={`mb-6 rounded-2xl p-4 md:p-5 border-2 ${
            current?.is_dev_mode
              ? 'bg-[var(--status-warning-default)]/5 border-[var(--status-warning-default)]/30'
              : 'bg-[var(--status-success-default)]/5 border-[var(--status-success-default)]/30'
          }`}>
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                current?.is_dev_mode
                  ? 'bg-[var(--status-warning-default)]/10 text-[var(--status-warning-default)]'
                  : 'bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]'
              }`}>
                {current?.is_dev_mode ? '🧪' : '✨'}
              </div>
              <div className="flex-1">
                <div className="font-semibold text-[var(--text-default)] text-sm">
                  {current?.is_dev_mode ? '当前为开发模式' : '已配置真实 LLM'}
                </div>
                <div className="text-xs text-[var(--text-tertiary)] mt-0.5">
                  {current?.is_dev_mode
                    ? '所有对话/辅导会走本地兜底（不消耗 token，功能可正常演示）'
                    : `模型：${current?.model} · ${current?.base_url}`}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 space-y-5">
            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                API Base URL
              </label>
              <input
                ref={initialFocusRef}
                type="text"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="https://api.openai.com/v1"
                className="w-full px-3.5 py-2.5 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
              />
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                兼容 OpenAI 协议的服务地址。讯飞星火：<code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">https://spark-api-open.xf-yun.com/v1</code>
              </p>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                API Key
              </label>
              <div className="relative">
                <input
                  type={showKey ? 'text' : 'password'}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={current?.api_key_masked === '未配置' ? '请输入 API Key' : `当前：${current?.api_key_masked}（输入新值覆盖）`}
                  className="w-full px-3.5 py-2.5 pr-24 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
                  autoComplete="off"
                  spellCheck={false}
                />
                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setShowKey((v) => !v)}
                    className="px-2 py-1 text-xs text-[var(--text-secondary)] hover:text-[var(--text-brand)] rounded-md hover:bg-[var(--bg-base-secondary)] transition-colors"
                  >
                    {showKey ? '隐藏' : '显示'}
                  </button>
                </div>
              </div>
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                API Key 永不完整回显。留空保存不会改动当前 Key。{current?.api_key_masked !== '未配置' && (
                  <button
                    onClick={handleClearKey}
                    disabled={saving}
                    className="ml-2 text-[var(--status-error-default)] hover:underline disabled:opacity-50"
                  >
                    清除 Key
                  </button>
                )}
              </p>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                模型名称
              </label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                placeholder="generalv3.5"
                className="w-full px-3.5 py-2.5 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
              />
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                例如讯飞 <code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">generalv3.5</code>、<code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">4.0Ultra</code>、DeepSeek <code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">deepseek-chat</code>
              </p>
            </div>

            {error && (
              <div className="p-3.5 rounded-xl bg-[var(--status-error-default)]/10 text-[var(--status-error-default)] text-sm flex items-center gap-2">
                <X className="w-5 h-5 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="p-3.5 rounded-xl bg-[var(--status-success-default)]/10 text-[var(--status-success-default)] text-sm flex items-center gap-2">
                <Check className="w-5 h-5 flex-shrink-0" />
                <span>{success}</span>
              </div>
            )}

            {testResult && (
              <div className={`p-3.5 rounded-xl text-sm flex items-start gap-2 ${
                testResult.success
                  ? 'bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]'
                  : 'bg-[var(--status-error-default)]/10 text-[var(--status-error-default)]'
              }`}>
                {testResult.success ? (
                  <Check className="w-5 h-5 flex-shrink-0 mt-0.5" />
                ) : (
                  <X className="w-5 h-5 flex-shrink-0 mt-0.5" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="font-semibold mb-0.5">
                    {testResult.success ? '连接成功' : '连接失败'}
                    {testResult.latency_ms > 0 && (
                      <span className="ml-2 text-xs font-normal opacity-75">
                        耗时 {testResult.latency_ms} ms
                      </span>
                    )}
                  </div>
                  {testResult.success ? (
                    <div className="text-xs opacity-90 break-all">
                      模型回复：<span className="font-mono bg-black/5 px-1.5 py-0.5 rounded">{testResult.response || '(空响应)'}</span>
                    </div>
                  ) : (
                    <div className="text-xs opacity-90 break-all">
                      {testResult.error}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="flex items-center gap-3 pt-2">
              <button
                onClick={handleTest}
                disabled={testing}
                className="px-5 py-3 rounded-xl border-2 border-[var(--bg-brand)] text-[var(--text-brand)] font-semibold hover:bg-[var(--bg-brand)]/5 active:bg-[var(--bg-brand)]/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
              >
                {testing ? (
                  <>
                    <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    测试中…
                  </>
                ) : (
                  <>🔌 测试连接</>
                )}
              </button>
              <button
                onClick={handleSave}
                disabled={!hasChanges || saving}
                className="flex-1 md:flex-none md:px-8 py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] active:bg-[var(--bg-brand-active)] disabled:opacity-40 disabled:cursor-not-allowed transition-colors shadow-[var(--shadow-brand)] flex items-center justify-center gap-2"
              >
                {saving ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    保存中…
                  </>
                ) : (
                  <>保存配置</>
                )}
              </button>
              {hasChanges && (
                <button
                  onClick={handleReset}
                  disabled={saving}
                  className="px-5 py-3 rounded-xl border-2 border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-semibold hover:bg-[var(--bg-base-secondary)] disabled:opacity-50 transition-colors"
                >
                  取消改动
                </button>
              )}
            </div>
          </div>

          <div className="mt-4 p-4 rounded-xl bg-[var(--bg-base-tertiary)] text-xs text-[var(--text-tertiary)] leading-relaxed">
            <strong className="text-[var(--text-secondary)]">💡 提示：</strong>
            配置会保存到 <code className="px-1 py-0.5 rounded bg-white">backend/.env</code>，重启后端也保留。
            不配置时也能使用（开发模式会给出本地兜底回复，方便演示）。
          </div>

          {/* ────── Embedding 配置区块（RAG 教材问答用） ────── */}
          <div className="mt-10 mb-6">
            <h2 className="text-xl md:text-2xl font-bold text-[var(--text-default)] mb-2">
              Embedding 向量模型
            </h2>
            <p className="text-[var(--text-secondary)] text-sm md:text-base">
              RAG 教材语义检索用。将教材段落和你的提问都转成向量，找到最相关的原文。兼容 OpenAI 协议的 embedding 服务（如火山方舟 Ark、OpenAI 等）。
            </p>
          </div>

          <div className={`mb-6 rounded-2xl p-4 md:p-5 border-2 ${
            embCurrent?.is_configured
              ? 'bg-[var(--status-success-default)]/5 border-[var(--status-success-default)]/30'
              : 'bg-[var(--status-warning-default)]/5 border-[var(--status-warning-default)]/30'
          }`}>
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                embCurrent?.is_configured
                  ? 'bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]'
                  : 'bg-[var(--status-warning-default)]/10 text-[var(--status-warning-default)]'
              }`}>
                {embCurrent?.is_configured ? '🎯' : '⚠️'}
              </div>
              <div className="flex-1">
                <div className="font-semibold text-[var(--text-default)] text-sm">
                  {embCurrent?.is_configured ? 'RAG 语义检索已就绪' : '未配置 Embedding（RAG 回退到关键词匹配）'}
                </div>
                <div className="text-xs text-[var(--text-tertiary)] mt-0.5">
                  {embCurrent?.is_configured
                    ? `模型：${embCurrent?.model} · 向量维度：${embCurrent?.dim} · ${embCurrent?.base_url}`
                    : '不配置时，教材检索会用 TF-IDF 关键词匹配（语义能力弱）'}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 space-y-5">
            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                Embedding Base URL
              </label>
              <input
                type="text"
                value={embBaseUrl}
                onChange={(e) => setEmbBaseUrl(e.target.value)}
                placeholder="https://ark.cn-beijing.volces.com/api/plan/v3"
                className="w-full px-3.5 py-2.5 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
              />
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                火山方舟 Agent Plan：<code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">https://ark.cn-beijing.volces.com/api/plan/v3</code>
              </p>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                Embedding API Key
              </label>
              <div className="relative">
                <input
                  type={embShowKey ? 'text' : 'password'}
                  value={embApiKey}
                  onChange={(e) => setEmbApiKey(e.target.value)}
                  placeholder={embCurrent?.api_key_masked === '未配置' ? '请输入 Embedding API Key' : `当前：${embCurrent?.api_key_masked}（输入新值覆盖）`}
                  className="w-full px-3.5 py-2.5 pr-24 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
                  autoComplete="off"
                  spellCheck={false}
                />
                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setEmbShowKey((v) => !v)}
                    className="px-2 py-1 text-xs text-[var(--text-secondary)] hover:text-[var(--text-brand)] rounded-md hover:bg-[var(--bg-base-secondary)] transition-colors"
                  >
                    {embShowKey ? '隐藏' : '显示'}
                  </button>
                </div>
              </div>
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                Agent Plan 专属 API Key，不能和 LLM Key 混用。API Key 永不完整回显。
              </p>
            </div>

            <div>
              <label className="block text-sm font-semibold text-[var(--text-default)] mb-1.5">
                Embedding 模型
              </label>
              <input
                type="text"
                value={embModel}
                onChange={(e) => setEmbModel(e.target.value)}
                placeholder="doubao-embedding-vision"
                className="w-full px-3.5 py-2.5 rounded-xl border-2 border-[var(--border-neutral-l1)] focus:border-[var(--bg-brand)] focus:outline-none text-sm font-mono text-[var(--text-default)] placeholder:text-[var(--text-tertiary)]"
              />
              <p className="text-xs text-[var(--text-tertiary)] mt-1.5">
                火山方舟：<code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">doubao-embedding-vision</code>；OpenAI：<code className="px-1 py-0.5 rounded bg-[var(--bg-base-secondary)]">text-embedding-3-small</code>
              </p>
            </div>

            {embError && (
              <div className="p-3.5 rounded-xl bg-[var(--status-error-default)]/10 text-[var(--status-error-default)] text-sm flex items-center gap-2">
                <X className="w-5 h-5 flex-shrink-0" />
                <span>{embError}</span>
              </div>
            )}

            {embSuccess && (
              <div className="p-3.5 rounded-xl bg-[var(--status-success-default)]/10 text-[var(--status-success-default)] text-sm flex items-center gap-2">
                <Check className="w-5 h-5 flex-shrink-0" />
                <span>{embSuccess}</span>
              </div>
            )}

            {embTestResult && (
              <div className={`p-3.5 rounded-xl text-sm flex items-start gap-2 ${
                embTestResult.success
                  ? 'bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]'
                  : 'bg-[var(--status-error-default)]/10 text-[var(--status-error-default)]'
              }`}>
                {embTestResult.success ? (
                  <Check className="w-5 h-5 flex-shrink-0 mt-0.5" />
                ) : (
                  <X className="w-5 h-5 flex-shrink-0 mt-0.5" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="font-semibold mb-0.5">
                    {embTestResult.success ? 'Embedding 连接成功' : 'Embedding 连接失败'}
                    {embTestResult.latency_ms > 0 && (
                      <span className="ml-2 text-xs font-normal opacity-75">
                        耗时 {embTestResult.latency_ms} ms
                      </span>
                    )}
                  </div>
                  {embTestResult.success ? (
                    <div className="text-xs opacity-90">
                      返回向量维度：<span className="font-mono bg-black/5 px-1.5 py-0.5 rounded">{embTestResult.dim}</span>
                    </div>
                  ) : (
                    <div className="text-xs opacity-90 break-all">
                      {embTestResult.error}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="flex items-center gap-3 pt-2">
              <button
                onClick={handleEmbTest}
                disabled={embTesting}
                className="px-5 py-3 rounded-xl border-2 border-[var(--bg-brand)] text-[var(--text-brand)] font-semibold hover:bg-[var(--bg-brand)]/5 active:bg-[var(--bg-brand)]/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
              >
                {embTesting ? (
                  <>
                    <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    测试中…
                  </>
                ) : (
                  <>🔌 测试 Embedding</>
                )}
              </button>
              <button
                onClick={handleEmbSave}
                disabled={!embHasChanges || embSaving}
                className="flex-1 md:flex-none md:px-8 py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] active:bg-[var(--bg-brand-active)] disabled:opacity-40 disabled:cursor-not-allowed transition-colors shadow-[var(--shadow-brand)] flex items-center justify-center gap-2"
              >
                {embSaving ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    保存中…
                  </>
                ) : (
                  <>保存 Embedding 配置</>
                )}
              </button>
              {embHasChanges && (
                <button
                  onClick={handleEmbReset}
                  disabled={embSaving}
                  className="px-5 py-3 rounded-xl border-2 border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-semibold hover:bg-[var(--bg-base-secondary)] disabled:opacity-50 transition-colors"
                >
                  取消改动
                </button>
              )}
            </div>
          </div>

          <div className="mt-4 mb-8 p-4 rounded-xl bg-[var(--bg-base-tertiary)] text-xs text-[var(--text-tertiary)] leading-relaxed">
            <strong className="text-[var(--text-secondary)]">💡 提示：</strong>
            改动 Embedding 配置后，RAG 引擎会在下次问答时自动用新配置重建。已建好的教材索引仍会保留在 <code className="px-1 py-0.5 rounded bg-white">backend/data/chroma/</code>，如需完全重新索引，删掉该目录后重启后端即可。
          </div>
        </div>
      </div>
    </div>
  );
}
