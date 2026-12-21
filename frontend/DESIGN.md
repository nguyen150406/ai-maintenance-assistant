# AMA design system

How the web app looks, why, and how to add to it. The code is the reference: [`src/styles/tokens.css`](src/styles/tokens.css) for values, [`src/components/ui.tsx`](src/components/ui.tsx) for parts. If this page and the code disagree, fix this page.

## Who it is for

Someone at home whose appliance has stopped working, often with a phone in one hand. They want three things: what is wrong, what to do now, and whether it is safe. Each screen answers one of these first.

## Principles

1. **One thing to do now.** The current step is the only panel in a conversation. Finished steps fold to a line. A new screen has one primary button at most.
2. **Safety outranks everything.** Warnings come before the instruction they belong to. A safety stop fills the column, does not animate, and is announced to screen readers.
3. **Show the source, never decorate it.** Every claim that has a citation shows it. We show only what the API returns: no invented ratings, confidence, page numbers or progress.
4. **Quiet by default.** Text on a plain background, separated by space and hairlines. A border, fill or shadow must mean "separate object" or "can be pressed".
5. **Colour has a meaning.** See the table below.

## Identity

| Element | Meaning | Use |
|---|---|---|
| **Dial** (`<Dial>`) | The programme knob of an appliance; the AMA mark | Points to the chosen device on the start page and moves while an answer is prepared. Do not add it as decoration elsewhere |
| **Readout** (`.readout`) | An error code as the appliance's display shows it | Error codes only |
| **Petroleum green** (`--accent`) | AMA, and whatever is pressed or active | Primary button, links, current step, selected item |
| **Be Vietnam Pro** | Drawn for Vietnamese, so stacked marks (ế, ậ, ỡ) stay clear | All text, weights 400, 500, 600. JetBrains Mono for codes |

## Tokens

Only `tokens.css` may hold raw colours, durations and shadows. `light-dark()` holds both colour schemes in one place, so a component that uses tokens gets dark mode for free.

| Group | Tokens | Notes |
|---|---|---|
| Surfaces | `--bg`, `--bg-sunken`, `--surface`, `--surface-raised`, `--message`, `--hover`, `--selected` | From back to front. `--message` is the user's own bubble |
| Text | `--text`, `--text-2`, `--text-3` | Content, supporting, metadata. All reach 4.5:1 on `--bg` and `--surface` |
| Lines | `--divider`, `--border`, `--border-field` | Hairline, edge of an object, edge of something you can use (3:1) |
| Brand | `--accent`, `--accent-strong`, `--accent-soft`, `--on-accent` | |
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
| Status | `Badge` with a `Tone` | The tone comes from `lib/labels.ts`, not from the page |
| Message in the page | `Notice` | `role="alert"` only when the user must act now |
| Message after an action | `toast()` | Never for errors: they stay beside their cause |
| Nothing to show | `EmptyState` | Say why it is empty and what to do next |
| Loading | `Skeleton` | |
| Ask before deleting | `Confirm` | Names the item and says it cannot be undone. Never `window.confirm` |
| Focused task | `Dialog` (`sheet` = side panel, bottom sheet on phones) | Native `<dialog>`: focus and Escape come for free |

Product parts: `Shell` (sidebar, menus, sign-in check), `Composer`, `Reply` (finding, step, safety stop, endings), `Evidence` (markers, source card, source list), `CasePanel` (what is known so far), `SlotPicker`, `PhotoUpload`, `Report` (sheet for a technician), `Thinking`, `StateBar`.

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

- add gradients, glass, glow, coloured side stripes, or cards inside cards
- add a button that does nothing, or a number the API did not send
- write a colour, shadow or duration outside `tokens.css`
- make a safety message smaller, foldable or dismissible
