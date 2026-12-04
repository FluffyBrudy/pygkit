export const PYODIDE_VERSION = "0.29.3";
export const PYGAME_CE_PIN = "2.5.6.dev2";
export const PYODIDE_BASE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
export const PYGKIT_WHEEL_URL = "/wheels/pygkit-2.3.0-py3-none-any.whl";

export type ParamValue = number | boolean | string;
export type ParamMap = Record<string, ParamValue>;

type PyodideInterface = {
  loadPackage: (pkgs: string | string[]) => Promise<void>;
  runPythonAsync: (code: string) => Promise<unknown>;
  globals: {
    get: (name: string) => unknown;
    set: (name: string, val: unknown) => void;
  };
  toPy: (val: unknown) => unknown;
  canvas: {
    setCanvas2D: (canvas: HTMLCanvasElement) => void;
  };
};

declare global {
  interface Window {
    loadPyodide?: (opts: { indexURL: string }) => Promise<PyodideInterface>;
    __pygkitOutput?: (text: string, isError: boolean) => void;
  }
}

let scriptPromise: Promise<void> | null = null;
let pyodidePromise: Promise<PyodideInterface> | null = null;
let installedDeps = false;

function loadPyodideScript(): Promise<void> {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Pyodide runs in the browser only."));
  }
  if (window.loadPyodide) return Promise.resolve();
  if (scriptPromise) return scriptPromise;

  scriptPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `${PYODIDE_BASE_URL}pyodide.js`;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => {
      scriptPromise = null;
      reject(new Error(`Failed to load Pyodide ${PYODIDE_VERSION} from CDN.`));
    };
    document.head.appendChild(script);
  });
  return scriptPromise;
}

const HARNESS_PYTHON = `
import asyncio
import io
import json
import sys
import traceback
import js

PLAYGROUND_PARAMS = {}
PLAYGROUND_ACTIONS = []
PLAYGROUND_MOUSE = {"x": 320.0, "y": 200.0, "inside": False}
_CURRENT_TASK = None

class _JsWriter(io.TextIOBase):
    def __init__(self, is_err=False):
        self.is_err = is_err
        self._buf = ""

    def write(self, s):
        if not s:
            return 0
        self._buf += s
        while "\\n" in self._buf:
            line, self._buf = self._buf.split("\\n", 1)
            if line:
                cb = getattr(js.window, "__pygkitOutput", None)
                if cb:
                    cb(line, self.is_err)
        return len(s)

    def flush(self):
        if self._buf:
            cb = getattr(js.window, "__pygkitOutput", None)
            if cb:
                cb(self._buf, self.is_err)
            self._buf = ""

sys.stdout = _JsWriter(False)
sys.stderr = _JsWriter(True)

def _playground_set_params(json_str):
    PLAYGROUND_PARAMS.clear()
    PLAYGROUND_PARAMS.update(json.loads(json_str))

def _playground_push_action(action_id):
    PLAYGROUND_ACTIONS.append(str(action_id))

def _playground_set_mouse(x, y, inside):
    PLAYGROUND_MOUSE["x"] = float(x)
    PLAYGROUND_MOUSE["y"] = float(y)
    PLAYGROUND_MOUSE["inside"] = bool(inside)

async def _playground_stop():
    global _CURRENT_TASK
    if _CURRENT_TASK is not None and not _CURRENT_TASK.done():
        _CURRENT_TASK.cancel()
        try:
            await _CURRENT_TASK
        except BaseException:
            pass
    _CURRENT_TASK = None

async def _playground_launch(source):
    global _CURRENT_TASK
    await _playground_stop()
    PLAYGROUND_ACTIONS.clear()
    ns = {
        "__name__": "__main__",
        "PLAYGROUND_PARAMS": PLAYGROUND_PARAMS,
        "PLAYGROUND_ACTIONS": PLAYGROUND_ACTIONS,
        "PLAYGROUND_MOUSE": PLAYGROUND_MOUSE,
    }
    try:
        code_obj = compile(source, "<playground.py>", "exec")
        exec(code_obj, ns)
    except BaseException:
        traceback.print_exc()
        return

    entry = ns.get("main")
    if not callable(entry):
        print("Define async def main() in your script to run the loop.", file=sys.stderr)
        return

    async def _runner():
        try:
            res = entry()
            if asyncio.iscoroutine(res):
                await res
        except asyncio.CancelledError:
            try:
                import pygame
                if pygame.get_init():
                    pygame.quit()
            except Exception:
                pass
        except BaseException:
            traceback.print_exc()

    _CURRENT_TASK = asyncio.create_task(_runner())
`;

export async function ensurePyodide(
  canvas: HTMLCanvasElement,
  onStatus: (msg: string) => void,
  onOutput: (line: string, isError: boolean) => void,
): Promise<PyodideInterface> {
  window.__pygkitOutput = onOutput;
  onStatus(`Loading Pyodide ${PYODIDE_VERSION}…`);
  await loadPyodideScript();

  if (!pyodidePromise) {
    pyodidePromise = window.loadPyodide!({ indexURL: PYODIDE_BASE_URL }).catch(
      (err) => {
        pyodidePromise = null;
        throw err;
      },
    );
  }
  const pyodide = await pyodidePromise;
  pyodide.canvas.setCanvas2D(canvas);

  if (!installedDeps) {
    onStatus(`Loading pygame-ce ${PYGAME_CE_PIN} & micropip…`);
    await pyodide.loadPackage(["pygame-ce", "micropip"]);
    onStatus("Installing pygkit 2.3.0 wheel…");
    const wheelUrl = `${window.location.origin}${PYGKIT_WHEEL_URL}`;
    await pyodide.runPythonAsync(`
import micropip
await micropip.install(${JSON.stringify(wheelUrl)}, deps=False)
`);
    await pyodide.runPythonAsync(HARNESS_PYTHON);
    installedDeps = true;
  }

  return pyodide;
}

export async function syncParams(
  pyodide: PyodideInterface,
  params: ParamMap,
): Promise<void> {
  const fn = pyodide.globals.get("_playground_set_params") as
    | ((s: string) => void)
    | undefined;
  if (fn) {
    fn(JSON.stringify(params));
  }
}

export async function pushAction(
  pyodide: PyodideInterface,
  actionId: string,
): Promise<void> {
  const fn = pyodide.globals.get("_playground_push_action") as
    | ((s: string) => void)
    | undefined;
  if (fn) {
    fn(actionId);
  }
}

export function setMousePos(
  pyodide: PyodideInterface | null,
  x: number,
  y: number,
  inside: boolean,
): void {
  if (!pyodide) return;
  const fn = pyodide.globals.get("_playground_set_mouse") as
    | ((x: number, y: number, inside: boolean) => void)
    | undefined;
  if (fn) {
    fn(x, y, inside);
  }
}

export async function runPlaygroundCode(
  pyodide: PyodideInterface,
  canvas: HTMLCanvasElement,
  width: number,
  height: number,
  params: ParamMap,
  source: string,
): Promise<void> {
  canvas.width = width;
  canvas.height = height;
  pyodide.canvas.setCanvas2D(canvas);
  await syncParams(pyodide, params);
  const launcher = pyodide.globals.get("_playground_launch") as (
    src: string,
  ) => Promise<void>;
  await launcher(source);
}

export async function stopPlayground(
  pyodide: PyodideInterface | null,
): Promise<void> {
  if (!pyodide) return;
  const stopper = pyodide.globals.get("_playground_stop") as
    | (() => Promise<void>)
    | undefined;
  if (stopper) {
    await stopper();
  }
}
