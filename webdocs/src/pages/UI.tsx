import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "at-a-glance", label: "At a glance" },
  { id: "setup", label: "Smallest working setup" },
  { id: "widgets", label: "Widgets & layouts" },
  { id: "styling", label: "UIStyle & Skin" },
  { id: "events-update-render", label: "Events -> Update -> Render" },
  { id: "recipes", label: "Recipes" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "widgets", label: "Widgets" },
  { id: "styling", label: "Styling" },
  { id: "events-update-render", label: "Lifecycle" },
  { id: "recipes", label: "Recipes" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function UI() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Build HUDs, menus, and dialogs
      </h1>
      <p className="mt-2 text-base text-muted">
        Box-model widgets (<code className="inline-code">Button</code>,{" "}
        <code className="inline-code">Panel</code>,{" "}
        <code className="inline-code">ProgressBarUI</code>,{" "}
        <code className="inline-code">CooldownOverlay</code>,{" "}
        <code className="inline-code">DialogBox</code>) with dict styling and
        layout containers (<code className="inline-code">Container</code>,{" "}
        <code className="inline-code">Menubar</code>,{" "}
        <code className="inline-code">AnchorLayout</code>,{" "}
        <code className="inline-code">HBox</code>/
        <code className="inline-code">VBox</code>/
        <code className="inline-code">GridBox</code>).
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[ui]"
        since="2.3.0"
        demo={{ label: "ui_demo.py", to: "/examples#ui" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/ui.png"
          alt="ui_demo.py showing ProgressBarUI and CooldownOverlay icons inside HBox and AnchorLayout"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">ui_demo.py</code>: smooth-interpolated{" "}
          <code className="inline-code">ProgressBarUI</code> and{" "}
          <code className="inline-code">Timer</code>-driven{" "}
          <code className="inline-code">CooldownOverlay</code> cells anchored in
          an <code className="inline-code">AnchorLayout</code>.
        </figcaption>
      </figure>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="ui_menubar_setup.py"
        code={`import pygame
from pygkit.ui import Button, Menubar, VBox

bar = Menubar(width=600, height=240)
menu = VBox(gap=8, align="center")

start_btn = Button(font, "Start")
start_btn.on_press.connect(lambda btn: print("Start pressed"))
menu.add(start_btn)
bar.add(menu, anchor="midtop", dy=40)

# Inside loop:
for event in pygame.event.get():
    bar.handle_event(event)
bar.update(dt)
bar.render(screen)`}
      />

      <h2 id="widgets" className="doc-h2">
        Widgets &amp; layouts
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Component</th>
              <th>Role</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">Button</td>
              <td>
                Clickable label/icon button with <code className="inline-code">on_press</code>{" "}
                signal, hover/pressed/disabled states, and optional image skin.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Panel</td>
              <td>Styled container surface, polygon frame, or background-image panel.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">ProgressBarUI</td>
              <td>
                Interpolated bar (<code className="inline-code">set_progress(0..1)</code>)
                supporting solid styles or track/fill images.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">CooldownOverlay</td>
              <td>
                Reads an external <code className="inline-code">Timer</code> and
                draws a radial/sweep mask until <code className="inline-code">timer.reached</code>.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">DialogBox</td>
              <td>
                Typewriter dialog panel configured with{" "}
                <code className="inline-code">DialogConfig</code>,{" "}
                <code className="inline-code">set_dialog(speaker, text)</code>,{" "}
                <code className="inline-code">skip_to_end()</code>, and{" "}
                <code className="inline-code">advance()</code>.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Container / Menubar</td>
              <td>
                Route <code className="inline-code">handle_event(event)</code>,{" "}
                <code className="inline-code">update(dt)</code>, and{" "}
                <code className="inline-code">render(screen)</code> to nested
                children. <code className="inline-code">Menubar</code> accepts{" "}
                <code className="inline-code">background_image=</code> (or{" "}
                <code className="inline-code">image=</code>, not both).
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">AnchorLayout / HBox / VBox / GridBox</td>
              <td>
                Position widgets without manual pixel math; nested layouts still
                dispatch mouse hits down to leaf buttons.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="styling" className="doc-h2">
        UIStyle &amp; Skin
      </h2>
      <Callout kind="note" title="UIOptions vs UIStyle (since 2.2.0)">
        <code className="inline-code">ButtonStyle</code> was removed in 2.2.0
        and <code className="inline-code">UIOptions</code> is geometry-only (
        <code className="inline-code">width</code>,{" "}
        <code className="inline-code">height</code>,{" "}
        <code className="inline-code">padding_x</code>,{" "}
        <code className="inline-code">padding_y</code>,{" "}
        <code className="inline-code">border_width</code>). Pass visual paint
        keys via <code className="inline-code">style=</code>.
      </Callout>

      <p className="doc-p">
        Every widget resolves one shared{" "}
        <code className="inline-code">UIStyle</code> dict: widget defaults, then
        your style, then the active state override. Styles are plain data, never
        mutated by pygkit, and safe to share across widgets.
      </p>

      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Key</th>
              <th>Type</th>
              <th>Effect</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">bg</td>
              <td className="font-mono text-xs">color</td>
              <td>Flat background fill.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">fg</td>
              <td className="font-mono text-xs">color</td>
              <td>Text and content ink.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">gradient</td>
              <td className="font-mono text-xs">(top, bottom) or None</td>
              <td>
                Vertical gradient. <code className="inline-code">None</code>{" "}
                removes an inherited gradient instead of inheriting it.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">border</td>
              <td className="font-mono text-xs">color</td>
              <td>
                Border stroke; pair it with{" "}
                <code className="inline-code">border_width</code> in{" "}
                <code className="inline-code">UIOptions</code>.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">radius</td>
              <td className="font-mono text-xs">int</td>
              <td>Corner radius in pixels (draw only).</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">shadow</td>
              <td className="font-mono text-xs">(dx, dy, color) or None</td>
              <td>Drop-shadow offset and color.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">offset_y</td>
              <td className="font-mono text-xs">int</td>
              <td>Content offset for pressed motion.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">hover / pressed / disabled / selected</td>
              <td className="font-mono text-xs">StatePaint</td>
              <td>Partial overrides; unspecified keys inherit.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h3 className="doc-h3">State priority and partial overrides</h3>
      <p className="doc-p">
        Button states resolve in this order:{" "}
        <code className="inline-code">
          disabled &gt; pressed &gt; hover &gt; selected &gt; normal
        </code>
        . Each state dict only overrides the keys it names. To remove a gradient
        in a state, write{" "}
        <code className="inline-code">"gradient": None</code>; omitting the key
        inherits the gradient.{" "}
        <code className="inline-code">selected</code> is application-controlled
        and never changes on click, so tabs and toggles call{" "}
        <code className="inline-code">button.set_selected(True)</code>.
      </p>

      <h3 className="doc-h3">Skin: per-state image frames</h3>
      <p className="doc-p">
        <code className="inline-code">Skin</code> is a{" "}
        <code className="inline-code">dict[str, pygame.Surface]</code> keyed by{" "}
        <code className="inline-code">normal</code>,{" "}
        <code className="inline-code">hover</code>,{" "}
        <code className="inline-code">pressed</code>, and{" "}
        <code className="inline-code">disabled</code> (
        <code className="inline-code">SKIN_STATE_KEYS</code>). Pass it as{" "}
        <code className="inline-code">Button(..., images=skin)</code> for
        pack-art frames. This is separate from{" "}
        <code className="inline-code">background_image=</code> (one clipped art
        layer) and <code className="inline-code">image=</code> (a foreground
        icon).
      </p>

      <CodeBlock
        scope="fragment"
        title="ui_style_skin.py"
        code={`import pygame
from pygkit.ui import Button, UIStyle

# Dict style: chrome is painted from these keys.
BTN: UIStyle = {
    "fg": "#fef9f4",
    "gradient": ("#353348", "#171923"),
    "border": "#433f56",
    "radius": 10,
    "shadow": (0, 3, "#00000040"),
    "hover": {"gradient": ("#45435c", "#262432")},
    "pressed": {"gradient": None, "bg": "#171923", "offset_y": 2},
    "disabled": {"gradient": None, "bg": (30, 30, 36, 255)},
}

# Skin: one pre-drawn surface per state.
skin = {
    "normal": pygame.image.load("ui/btn_normal.png"),
    "hover": pygame.image.load("ui/btn_hover.png"),
    "pressed": pygame.image.load("ui/btn_pressed.png"),
    "disabled": pygame.image.load("ui/btn_disabled.png"),
}
play = Button(font, "Play", style=BTN, padding_x=20, padding_y=6)
settings = Button(font, "Settings", images=skin, padding_x=20, padding_y=6)`}
      />

      <h3 className="doc-h3">Validate styles early</h3>
      <p className="doc-p">
        <code className="inline-code">validate_style(style)</code> raises a
        path-aware <code className="inline-code">ValueError</code> for unknown
        keys, nested states, or malformed values (for example{" "}
        <code className="inline-code">style.hover.gradient</code>). Call it once
        at startup when you load a theme from data.
      </p>

      <h2 id="events-update-render" className="doc-h2">
        Events -&gt; Update -&gt; Render
      </h2>
      <ol className="my-3 list-decimal space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>
          <strong>Events:</strong> Pass each Pygame event to{" "}
          <code className="inline-code">container.handle_event(event)</code> or{" "}
          <code className="inline-code">menubar.handle_event(event)</code>.
          Hit-testing is active from the first rendered frame.
        </li>
        <li>
          <strong>Update:</strong> Advance any external{" "}
          <code className="inline-code">Timer</code> objects owned by{" "}
          <code className="inline-code">CooldownOverlay</code>, then call{" "}
          <code className="inline-code">update(dt)</code> (seconds).
        </li>
        <li>
          <strong>Render:</strong> Draw UI last (after scene and{" "}
          <code className="inline-code">LightMap.apply</code>) so lighting does
          not darken HUD text or buttons.
        </li>
      </ol>

      <h2 id="recipes" className="doc-h2">
        Recipes
      </h2>
      <h3 className="doc-h3">HUD health bar + skill cooldowns</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_hud.py"
        code={`import pygame
from pygkit.ui import AnchorLayout, CooldownOverlay, HBox, ProgressBarUI
from pygkit.utils import Timer

hp = ProgressBarUI(width=260, height=18, style={"fg": (220, 60, 60), "bg": (55, 20, 20)})
hp.set_progress(0.75)

dash_timer = Timer(3.0, start_finished=True)
dash_cd = CooldownOverlay(dash_timer, 48, style={"border": (100, 200, 255), "radius": 6})

skills = HBox(gap=10)
skills.add(dash_cd)
hud = AnchorLayout(pygame.Rect(0, 0, 800, 600))
hud.add(skills, anchor="bottomleft", offset=(20, -20))

# Per frame:
dash_timer.update(dt)
hp.update(dt)
hud.update(dt)
hp.render(screen, (20, 20))
hud.render(screen)`}
      />

      <h3 className="doc-h3">Shared button UIStyle</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_button_style.py"
        code={`from pygkit.ui import Button, UIStyle

BTN_STYLE: UIStyle = {
    "fg": "#fef9f4",
    "gradient": ("#353348", "#171923"),
    "border": "#433f56",
    "radius": 10,
    "hover": {"gradient": ("#45435c", "#262432")},
    "pressed": {"gradient": None, "bg": "#171923", "offset_y": 2},
    "disabled": {"gradient": None, "bg": (30, 30, 36, 255)},
}

play_btn = Button(font, "Play", style=BTN_STYLE, padding_x=20, padding_y=6)`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Widget does not appear",
            cause: "Widget was not added to a rendered Container/Menubar, or width/height is 0",
            fix: "Add the widget to your root layout or call widget.render(screen, pos) with positive size.",
          },
          {
            symptom: "Button click does nothing",
            cause: "handle_event(event) not called, enabled=False, or render() has not positioned layout children yet",
            fix: "Forward events every frame, ensure enabled=True, and render the container.",
          },
          {
            symptom: "Style change raises or is ignored",
            cause: "Appearance key passed in UIOptions instead of style=, or misspelled UIStyle key",
            fix: "Move bg/fg/gradient/border/radius/shadow into style={} and validate with validate_style().",
          },
          {
            symptom: "Gradient still shows in a state that should remove it",
            cause: "State dict omits the key instead of setting it to None",
            fix: 'Write "gradient": None in that state; omitted keys inherit the parent value.',
          },
          {
            symptom: "Selected tab or toggle never changes look",
            cause: "selected is application-controlled and does not follow clicks",
            fix: "Call button.set_selected(True/False) from your tab or toggle logic.",
          },
          {
            symptom: "Per-state skin frames are ignored",
            cause: "Skin dict passed as background_image= instead of images=",
            fix: "Pass the normal/hover/pressed/disabled dict as Button(..., images=skin).",
          },
          {
            symptom: "Border color is set but nothing draws",
            cause: "border_width is 0 in UIOptions",
            fix: "Set border_width alongside the style border color.",
          },
          {
            symptom: "Cooldown sweep stays frozen",
            cause: "Timer.update(dt) is not called each frame",
            fix: "CooldownOverlay reads the Timer; update the Timer with dt in seconds.",
          },
          {
            symptom: "UI gets darkened by lighting",
            cause: "Rendered before LightMap.apply(scene)",
            fix: "Render UI onto screen after lightmap.apply().",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run UI demos"
        code={`python examples/ui_demo.py
python examples/menubar_demo.py
python examples/style_demo.py
python examples/dialog_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#ui" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported UI symbols.
      </p>
    </DocPage>
  );
}
