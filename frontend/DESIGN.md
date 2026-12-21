# AMA design system

How the web app looks, why, and how to add to it. The same design is in Figma: [AMA screens and components](https://www.figma.com/design/fgEdTaZfsdvwBpdJAbvhCp). The code is the reference: [`src/styles/tokens.css`](src/styles/tokens.css) for values, [`src/components/ui.tsx`](src/components/ui.tsx) for parts. If this page and the code disagree, fix this page.

## Who it is for

Someone at home whose appliance has stopped working, often with a phone in one hand. They want three things: what is wrong, what to do now, and whether it is safe. Each screen answers one of these first.

## Principles

1. **One thing to do now.** The current step is the only panel in a conversation. Finished steps fold to a line. A new screen has one primary button at most.
2. **Safety outranks everything.** Warnings come before the instruction they belong to. A safety stop fills the column, does not animate, and is announced to screen readers.
3. **Show the source, never decorate it.** Every claim that has a citation shows it. We show only what the API returns: no invented ratings, confidence, page numbers or progress.
4. **The appliance is on screen.** People recognise their machine faster than its name, so each device has a drawing, and its display shows the user's own error code. The drawing never points at a part: the API does not say where parts are.
5. **Friendly, but only one thing is loud.** Soft fills and round shapes for things that can be pressed; solid colour only for the primary button, the current step and a safety stop.
6. **Colour has a meaning.** See the tables below.

## Identity

| Element | Meaning | Use |
|---|---|---|
| **Appliance** (`<Appliance>`, `<DeviceTile>`) | The user's machine: washer, air conditioner, refrigerator, television | Device choice, lists, case file, ending. Unknown device: the tile shows a wrench. A new category needs a drawing in `Appliance.tsx`, a colour token and a `[data-device]` line in `ui.css` |
| **App frame** (`--canvas`, `.content`) | The page sits on a tinted canvas as one rounded sheet | Every signed-in page. Only the sheet scrolls on wide screens; on phones the page scrolls |
| **Dial** (`<Dial>`) | The programme knob of an appliance; the AMA mark | The logo, the assistant's avatar, and the waiting state, where it turns. Do not add it as decoration elsewhere |
| **Readout** (`.readout`) | An error code as the appliance's display shows it | Error codes only |
| **Petroleum green** (`--accent`) | AMA, and whatever is pressed or active | Primary button, links, current step, selected item |
| **Be Vietnam Pro** | Drawn for Vietnamese, so stacked marks (ế, ậ, ỡ) stay clear | All text, weights 400, 500, 600. JetBrains Mono for codes |

## Tokens

Only `tokens.css` may hold raw colours, durations and shadows. `light-dark()` holds both colour schemes in one place, so a component that uses tokens gets dark mode for free.

| Group | Tokens | Notes |
|---|---|---|
| Surfaces | `--canvas`, `--bg`, `--bg-sunken`, `--surface`, `--surface-raised`, `--message`, `--hover`, `--selected` | From back to front. `--message` with `--on-message` is the user's own bubble |
| Text | `--text`, `--text-2`, `--text-3` | Content, supporting, metadata. All reach 4.5:1 on `--bg` and `--surface` |
| Lines | `--divider`, `--border`, `--border-field` | Hairline, edge of an object, edge of something you can use (3:1) |
| Brand | `--accent`, `--accent-strong`, `--accent-soft`, `--on-accent` | |
| Devices | `--washer`, `--air-conditioner`, `--refrigerator`, `--television` | The plate behind a drawing and nothing else. Set `data-device` and use `--plate-of` |
| Meaning | `--ok`, `--warn`, `--danger`, `--stop` and `-soft` versions | Fixed, safety note, destructive or failed, safety stop |
| Type | `--t-display`, `--t-title`, `--t-heading`, `--t-instruction`, `--t-body`, `--t-ui`, `--t-label`, `--t-meta` | Use as `font: var(--t-ui)`. `--t-instruction` is for the current step only |
| Space | `--s1` to `--s16` | 4 px steps |
| Shape, depth | `--r-s` to `--r-xl`; `--e1` to `--e3` | `--e3` is for things that float: menus, dialogs |
| Motion | `--fast`, `--base`, `--slow`, `--ease` | |
| Sizes | `--hit` (44 px), `--measure` (44 rem), `--sidebar`, `--rail`, `--case` | |

Never use a meaning colour for decoration, and never rely on colour alone: a status has a word, a warning has an icon.

## Components

| Need | Use | Rule |
|---|---|---|
| Action | `Button` (`primary`, `secondary`, `ghost`, `danger`, `stop`) | The label says what happens: "Xóa phiên", not "OK" |
| Link that looks like a button | `<Link className={btn("primary")}>` | |
| Icon-only action | `IconButton` | `label` is required; it is also the tooltip |
| Form field | `Field` with an input or `Select` | Label above. A placeholder is an example, never the label |
| Filter a list | `SearchField`, `Tabs` | Search ignores accents through `matches()` in `lib/search.ts` |
| Device | `DeviceTile` (default, `medium`, `large`) | Pass `code` only at `large`: it is not readable smaller |
| Suggested question | `.pill` | One tap sends it, so it must read as a complete question |
| Status | `Badge` with a `Tone` | The tone comes from `lib/labels.ts`, not from the page |
| Message in the page | `Notice` | `role="alert"` only when the user must act now |
| Message after an action | `toast()` | Never for errors: they stay beside their cause |
| Nothing to show | `EmptyState` | Say why it is empty and what to do next |
| Loading | `Skeleton` | |
| Ask before deleting | `Confirm` | Names the item and says it cannot be undone. Never `window.confirm` |
| Focused task | `Dialog` (`sheet` = side panel, bottom sheet on phones) | Native `<dialog>`: focus and Escape come for free |

### Where the patterns come from

We studied these and rebuilt the pattern with our own tokens; no code or artwork is copied.

| Part | Studied |
|---|---|
| App frame, sidebar | shadcn/ui sidebar-08, coss ui, Linear |
| Start page | Nexign and Nixtio assistants (Dribbble) |
| Device drawings | RonDesignLab car assistant, Nebs smart home (Dribbble) |
| Message box | prompt-kit, Vercel AI Elements |
| Steps | ReUI stepper, iFixit guides |
| Sources | prompt-kit Source, Perplexity |
| Buttons, badges | HeroUI |
| Sign-in | shadcn/ui login-04 |

### Product parts

`Appliance` (drawings and tiles), `Shell` (sidebar, menus, sign-in check), `Composer`, `Reply` (finding, step, safety stop, endings), `Evidence` (markers, source card, source list), `CasePanel` (what is known so far), `SlotPicker`, `PhotoUpload`, `Report` (sheet for a technician), `Thinking`, `StateBar`.

## Add a screen

1. Wrap it in `<Shell>`, and put the content in `<div className="page">` with a `.page-head` that holds the only `h1`.
2. Build it from `ui.tsx`. If a part is missing and two screens need it, add it there with its styles in `ui.css`. Styles for one screen go in `app.css`.
3. Cover the four states: loading, empty, error, content.
4. Put API enum labels in `lib/labels.ts`. A raw enum value must never reach the page.
5. Check it at 360, 768 and 1440 px, light and dark, with the keyboard only, and with reduced motion.

Breakpoints: 80 rem (the case panel moves into a sheet), 56 rem (the sidebar becomes a drawer), 40 rem (phone).

## Accessibility: WCAG 2.2 AA

- Text 4.5:1; edges of controls 3:1; touch targets 44 px; links in text at least 24 px.
- Focus is always visible. Closing a dialog or source card returns focus to what opened it.
- New replies are announced politely; safety messages with `role="alert"`.
- Motion explains a change (a reply arrives, the dial moves on). It stops when the system asks for reduced motion.

## Words

- Vietnamese, plain, short: "Chưa hết lỗi", not "Trạng thái: thất bại". Sentence case.
- Say what happened and what to do next. An error never blames the user.
- Safety texts belong to the backend's Safety Gate. The UI may split them into lines but must not rewrite them.

## Do not

- add gradients (the appliance drawings are the exception), glass, glow, coloured side stripes, or cards inside cards
- use a device colour for a status, or a status colour for a device
- add a button that does nothing, or a number the API did not send
- write a colour, shadow or duration outside `tokens.css`
- make a safety message smaller, foldable or dismissible
