import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "setup", label: "Smallest working setup" },
  { id: "buses", label: "main vs sfx buses" },
  { id: "controls", label: "Play, volume, fade & stop" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "buses", label: "Buses" },
  { id: "controls", label: "Controls" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Audio() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Play music and sound effects on separate buses
      </h1>
      <p className="mt-2 text-base text-muted">
        <code className="inline-code">SoundManager</code> wraps{" "}
        <code className="inline-code">pygame.mixer</code> with dedicated{" "}
        <code className="inline-code">main</code> and{" "}
        <code className="inline-code">sfx</code> channel pools, per-bus volume
        scaling, and fades.
      </p>
      <PageMeta kind="Guide" requires="pygkit[audio]" since="2.3.0" />
      <SectionPills items={JUMPS} />

      <Callout kind="note" title="Docs-only reference">
        The audio API is concise and depends on local audio devices, so there is
        no visual gallery capture for it. Run{" "}
        <code className="inline-code">python examples/audio_demo.py</code>{" "}
        locally to test playback.
      </Callout>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="audio_setup.py"
        code={`import pygame
from pygkit.audio import SoundManager

pygame.init()
pygame.mixer.init()

sm = SoundManager(num_channels=8, main_channels=2)
sm.add_sound("assets/bgm.wav", "theme", kind="main", volume=0.7)
sm.add_sound("assets/laser.wav", "shoot", kind="sfx", volume=0.9)

sm.play("theme", kind="main")          # loops=-1 by default for main
sm.play("shoot", kind="sfx")           # loops=0 by default for sfx`}
      />

      <h2 id="buses" className="doc-h2">
        main vs sfx buses
      </h2>
      <p className="doc-p">
        <code className="inline-code">SoundManager</code> splits mixer channels
        into two pools: <code className="inline-code">main</code> (first{" "}
        <code className="inline-code">main_channels</code>, default 2) for music
        or ambience, and <code className="inline-code">sfx</code> (at least{" "}
        <code className="inline-code">DEFAULT_SFX_CHANNELS = 6</code> channels)
        for short sound effects. Effective channel volume is{" "}
        <code className="inline-code">master * bus_volume * sound_volume</code>.
      </p>

      <h2 id="controls" className="doc-h2">
        Play, volume, fade &amp; stop
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Method</th>
              <th>Signature</th>
              <th>Behavior</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">add_sound</td>
              <td className="font-mono text-xs">(path, key, kind="sfx", volume=1.0) -&gt; bool</td>
              <td>Loads a sound into the named bus; returns False on invalid kind or load error.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">play</td>
              <td className="font-mono text-xs">(key, kind="sfx", channel_id=None, loops=None, volume=None, fade_ms=0) -&gt; Channel</td>
              <td>Plays the registered sound; raises <code className="inline-code">KeyError</code> if missing.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">set_volume</td>
              <td className="font-mono text-xs">(value, kind=None, key=None)</td>
              <td>Sets master (<code className="inline-code">kind=None</code>), bus, or single-sound volume (0.0–1.0).</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">fadeout</td>
              <td className="font-mono text-xs">(time_ms, kind=None, key=None)</td>
              <td>Fades out active channels matching all, a bus, or a specific key.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">stop / stop_all</td>
              <td className="font-mono text-xs">stop(kind=None, key=None) / stop_all()</td>
              <td>Stops channels for a bus/key, or stops every channel in the manager.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "RuntimeError: pygame.mixer not initialized",
            cause: "SoundManager() constructed before pygame.mixer.init()",
            fix: "Call pygame.init() and pygame.mixer.init() before instantiating SoundManager.",
          },
          {
            symptom: "KeyError: Unknown sound",
            cause: "Missing key, add_sound() returned False, or sound registered under the other bus",
            fix: "Check add_sound() return value and pass the matching kind=('main' or 'sfx') to play().",
          },
          {
            symptom: "add_sound() returns False silently",
            cause: "Invalid kind (must be 'main' or 'sfx') or file missing / unsupported format",
            fix: "Verify file path exists and kind is 'main' or 'sfx'.",
          },
          {
            symptom: "Rapid SFX cuts off earlier sounds",
            cause: "SFX channel pool exhausted; SoundManager recycles the oldest sfx channel round-robin",
            fix: "Increase num_channels in SoundManager(num_channels=16, main_channels=2).",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run audio demo locally"
        code={`python examples/audio_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#audio" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported audio symbols.
      </p>
    </DocPage>
  );
}
