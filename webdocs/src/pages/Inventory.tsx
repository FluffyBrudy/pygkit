import { Link } from "react-router-dom";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "at-a-glance", label: "At a glance" },
  { id: "setup", label: "Smallest working setup" },
  { id: "configure", label: "InventoryConfig & ItemData" },
  { id: "recipe", label: "Potion + sword example" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "configure", label: "Config & ItemData" },
  { id: "recipe", label: "Recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Inventory() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Build grid inventories with stacking, weight, and drag-and-drop
      </h1>
      <p className="mt-2 text-base text-muted">
        Separate inventory state (<code className="inline-code">Inventory</code>)
        from screen rendering (<code className="inline-code">InventoryWidget</code>{" "}
        + <code className="inline-code">InventoryManager</code>) with{" "}
        <code className="inline-code">InventoryConfig</code> and{" "}
        <code className="inline-code">ItemData</code> dicts.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[inventory]"
        since="2.3.0"
        demo={{ label: "inventory_demo.py", to: "/examples#inventory" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/inventory.png"
          alt="inventory_demo.py showing grid slots, procedural icons, stack counts, and weight tracking"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">inventory_demo.py</code>: grid slots
          with procedural shapes, stack numbers, tooltips, and total weight.
        </figcaption>
      </figure>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="inventory_loop.py"
        code={`from pygkit.inventory import Inventory, InventoryManager, InventoryWidget

inv = Inventory("backpack", {"rows": 4, "cols": 6, "slot_size": 48, "auto_stack": True})
widget = InventoryWidget(inv, position=(40, 40), config=inv.config)

manager = InventoryManager()
manager.register_inventory(inv, widget)
manager.open_inventory("backpack")

# Per frame:
manager.handle_events(events)  # note plural: list of Pygame events
manager.update(dt)
manager.render(screen)`}
      />

      <h2 id="configure" className="doc-h2">
        InventoryConfig &amp; ItemData
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Dict</th>
              <th>Required / Key fields</th>
              <th>Purpose</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">InventoryConfig · layout</td>
              <td className="font-mono text-xs">
                rows, cols, slot_size, gap
              </td>
              <td>
                Grid shape. <code className="inline-code">slot_size</code> and{" "}
                <code className="inline-code">gap</code> accept an int or an{" "}
                <code className="inline-code">(x, y)</code> pair.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">InventoryConfig · behavior</td>
              <td className="font-mono text-xs">
                auto_stack, max_weight, allow_drag_drop,
                allow_right_click_split, allow_stack_swap
              </td>
              <td>
                Stacking and weight rules.{" "}
                <code className="inline-code">max_weight=None</code> means
                unlimited.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">InventoryConfig · appearance</td>
              <td className="font-mono text-xs">
                background_color, slot_empty_color, slot_filled_color,
                slot_highlight_color, slot_invalid_color, border_color,
                border_radius, border_width
              </td>
              <td>Panel and slot paint. These are the real color keys.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">InventoryConfig · tooltips</td>
              <td className="font-mono text-xs">
                tooltip_enabled, tooltip_delay
              </td>
              <td>
                <code className="inline-code">tooltip_delay</code> is in
                milliseconds.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">ItemData</td>
              <td className="font-mono text-xs">
                <strong>Required:</strong> id, name.{" "}
                <strong>Optional:</strong> icon_shape ("circle", "square",
                "diamond", "cross", "star"), icon_color, stack_size, weight,
                rarity, tags, description, value, use_callback
              </td>
              <td>Item definition passed to <code className="inline-code">add_item()</code>.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Inventory methods</td>
              <td className="font-mono text-xs">
                add_item(item_data, quantity=1), remove_item(item_id,
                quantity=1), get_events()
              </td>
              <td>
                Mutate slots and read emitted{" "}
                <code className="inline-code">InventoryEvent</code> entries.{" "}
                <code className="inline-code">get_events()</code> drains the
                queue.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Runtime objects</td>
              <td className="font-mono text-xs">
                ItemStack, InventoryEvent, Tooltip, DragDropState
              </td>
              <td>
                <code className="inline-code">ItemStack</code> wraps{" "}
                <code className="inline-code">ItemData</code> with quantity;{" "}
                <code className="inline-code">InventoryEvent</code> carries
                added/removed/moved changes; tooltip and drag state are owned by{" "}
                <code className="inline-code">InventoryWidget</code>.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="recipe" className="doc-h2">
        Potion + sword example
      </h2>
      <CodeBlock
        scope="fragment"
        title="recipe_potion_sword.py"
        code={`from pygkit.inventory import Inventory, InventoryConfig, ItemData

cfg: InventoryConfig = {
    "rows": 3,
    "cols": 5,
    "slot_size": 48,
    "auto_stack": True,
    "max_weight": 25.0,
}
bag = Inventory("hero", cfg)

potion: ItemData = {
    "id": "health_potion",
    "name": "Health Potion",
    "stack_size": 10,
    "weight": 0.4,
    "rarity": "common",
    "tags": ["consumable"],
    "icon_shape": "circle",
    "icon_color": (220, 60, 60, 255),
}
sword: ItemData = {
    "id": "iron_sword",
    "name": "Iron Sword",
    "stack_size": 1,
    "weight": 5.0,
    "rarity": "uncommon",
    "tags": ["weapon"],
    "icon_shape": "cross",
    "icon_color": (190, 200, 220, 255),
}

bag.add_item(potion, quantity=5)
bag.add_item(sword, quantity=1)
bag.remove_item("health_potion", quantity=1)`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Inventory panel does not render",
            cause: "open_inventory(id) was not called on InventoryManager",
            fix: "Call manager.open_inventory(inventory_id) or toggle_inventory().",
          },
          {
            symptom: "Drag-and-drop or tooltips ignore the mouse",
            cause: "manager.handle_events(events) not called, or passed a single Event instead of a list",
            fix: "Collect events = pygame.event.get() and pass the list to manager.handle_events(events).",
          },
          {
            symptom: "add_item() fails or adds 0 items",
            cause: "Missing id/name, inventory grid full, or max_weight exceeded",
            fix: "Ensure ItemData includes id and name, and check free slots and max_weight.",
          },
          {
            symptom: "Identical items occupy separate slots",
            cause: "stack_size=1 (default) or auto_stack=False",
            fix: "Set stack_size > 1 on ItemData and auto_stack=True in InventoryConfig.",
          },
          {
            symptom: "Panel or slot colors do not change",
            cause: "A generic colors key was used; InventoryConfig has no colors field",
            fix: "Use background_color, slot_empty_color, slot_filled_color, slot_highlight_color, slot_invalid_color, and border_color.",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run inventory demo"
        code={`python examples/inventory_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#inventory" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported inventory symbols.
      </p>
    </DocPage>
  );
}
