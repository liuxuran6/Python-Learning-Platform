/// <reference lib="webworker" />

// Pyodide Web Worker — runs Python code in-browser via WebAssembly
// No server-side execution needed. Safe sandbox.

import type { PyodideInterface } from 'pyodide';

let pyodide: PyodideInterface | null = null;
let loading = false;
let loadPromise: Promise<PyodideInterface> | null = null;
let loadStartTime = 0;
let lastProgressPercent = 0;

async function getPyodide(): Promise<PyodideInterface> {
  if (pyodide) return pyodide;
  if (loadPromise) return loadPromise;

  loading = true;
  loadStartTime = Date.now();
  lastProgressPercent = 0;
  loadPromise = (async () => {
    // Dynamic import of pyodide (only in worker context)
    self.postMessage({ type: 'status', message: 'loading', progress: 5, detail: '正在下载 Python 运行时...' });

    const { loadPyodide } = await import('pyodide');
    pyodide = await loadPyodide({
      indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.27.2/full/',
      stdout: (text: string) => {
        // stdout is handled by runPythonAsync's capture, so this is backup
      },
      stderr: (text: string) => {
        // stderr is handled inline
      },
    });

    self.postMessage({ type: 'status', message: 'loading', progress: 70, detail: '初始化 Python 环境...' });

    // Redirect Python's stdout/stderr to strings we can capture
    await pyodide.runPythonAsync(`
import sys
import io
_sys_stdout = io.StringIO()
_sys_stderr = io.StringIO()
sys.stdout = _sys_stdout
sys.stderr = _sys_stderr
`);

    loading = false;
    const elapsed = ((Date.now() - loadStartTime) / 1000).toFixed(1);
    self.postMessage({ type: 'status', message: 'ready', progress: 100, detail: `Python 环境就绪 (${elapsed}s)` });
    return pyodide;
  })();

  return loadPromise;
}

// Timeout wrapper
function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Execution timed out after ${ms / 1000}s`)), ms);
    promise.then(
      (val) => { clearTimeout(timer); resolve(val); },
      (err) => { clearTimeout(timer); reject(err); },
    );
  });
}

async function runPython(code: string): Promise<{
  success: boolean;
  output: string;
  error: string | null;
}> {
  if (!pyodide && !loading) {
    // Send loading status
    self.postMessage({ type: 'status', message: 'loading' });
  }

  try {
    const pd = await getPyodide();

    // Reset stdout/stderr buffers before each run
    await pd.runPythonAsync(`
_sys_stdout.truncate(0)
_sys_stdout.seek(0)
_sys_stderr.truncate(0)
_sys_stderr.seek(0)
`);

    // Run user code with timeout
    await withTimeout(
      pd.runPythonAsync(code),
      10000, // 10 second timeout
    );

    // Get captured stdout/stderr
    const stdout = pd.runPython('_sys_stdout.getvalue()');
    const stderr = pd.runPython('_sys_stderr.getvalue()');

    const output = [stdout, stderr].filter(Boolean).join('\n').trim();

    return {
      success: true,
      output: output || '(no output)',
      error: null,
    };
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    // Clean up Pyodide traceback noise
    const cleaned = message
      .replace(/File "<exec>",/g, 'Line')
      .replace(/File "\/lib\/python.*?\n/g, '')
      .replace(/PyodideExecutor/g, 'Code')
      .trim();

    return {
      success: false,
      output: '',
      error: cleaned || 'Unknown error',
    };
  }
}

// Normalize output for stdout comparison (trim, unify line endings)
function normalizeOutput(text: string): string {
  return text.replace(/\r\n/g, '\n').replace(/[ \t]+$/gm, '').trim();
}

// Judge user code against a code question's metadata.
// testcase mode: append test_code (asserts) after user code; no exception => pass.
// stdout mode: run user code, compare captured stdout with expected_output.
async function judgeCode(payload: {
  code: string;
  judgeMode: string;
  testCode?: string;
  expectedOutput?: string;
  match?: string;
}): Promise<{ passed: boolean; output: string; error: string | null }> {
  const { code, judgeMode, testCode = '', expectedOutput = '', match = 'exact' } = payload;

  if (judgeMode === 'testcase') {
    // Run user code first (surface its own runtime output/errors),
    // then run the asserts in the same session.
    const runResult = await runPython(code);
    if (!runResult.success) {
      return { passed: false, output: runResult.output, error: runResult.error };
    }
    const testResult = await runPython(testCode);
    if (testResult.success) {
      return { passed: true, output: runResult.output, error: null };
    }
    // Assertion failed or test raised — not passed
    return {
      passed: false,
      output: runResult.output,
      error: testResult.error || '测试用例未通过',
    };
  }

  // stdout mode
  const runResult = await runPython(code);
  if (!runResult.success) {
    return { passed: false, output: runResult.output, error: runResult.error };
  }
  const actual = normalizeOutput(runResult.output);
  const expected = normalizeOutput(expectedOutput);
  const passed = match === 'contains' ? actual.includes(expected) : actual === expected;
  return {
    passed,
    output: runResult.output,
    error: passed ? null : `输出与预期不一致。\n预期：${expected}\n实际：${actual}`,
  };
}

// Worker message handler
self.onmessage = async (e: MessageEvent) => {
  const { type, code } = e.data;

  if (type === 'run') {
    const result = await runPython(code);
    self.postMessage({ type: 'result', ...result });
  } else if (type === 'judge') {
    const result = await judgeCode(e.data);
    self.postMessage({ type: 'judged', ...result });
  } else if (type === 'status') {
    // Request for loading status
    if (loading) {
      self.postMessage({ type: 'status', message: 'loading' });
    } else if (pyodide) {
      self.postMessage({ type: 'status', message: 'ready' });
    } else {
      self.postMessage({ type: 'status', message: 'idle' });
    }
  }
};
