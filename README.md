# Good Claude Code

A reversible CSS patch for the official Claude Code extension in VS Code and Cursor. It brings Cursor-style typography and spacing to Claude conversations. This is an independent project, unaffiliated with Anthropic or Cursor.

The patch centers the conversation and input in a column up to 840 px wide. It uses the editor UI font, 14 px prose with 22 px line height, 16 px paragraph spacing, 8 px list gaps, compact headings, and 13 px code blocks. It also rounds prompt bubbles, tones down inline code colors, and brightens text in dark themes.

Only the installed extension's `webview/index.css` is modified. The patch leaves JavaScript, shortcuts, permissions, and conversation storage alone. Other views that share the Markdown renderer may inherit the styles.

## Quick start

Install the official Claude Code extension separately. You need Python 3.9 or later, write access to this directory and the extension stylesheet, and no third-party Python packages. Run these commands from the directory containing `patch.py` on the machine where the extension runs.

1. Check the target and generate an optional preview.

   ```sh
   python3 patch.py status
   python3 patch.py preview
   ```

   Confirm the printed target is the installation you want. Open the generated `preview.html` locally for a static typography comparison. It embeds the installed stylesheet and sample text. It does not run extension JavaScript or reproduce the full chat layout.

2. Apply the styles.

   ```sh
   python3 patch.py apply
   ```

3. Run **Developer: Reload Webviews** from the editor's Command Palette. If unavailable, use **Developer: Reload Window** when convenient.

To undo the change, run the following command against the same installation and reload the webviews again.

```sh
python3 patch.py restore
```

## Choose an installation

Automatic discovery checks standard VS Code, Cursor, and remote server extension directories. It skips obsolete installations and selects the newest eligible version per directory. If multiple directories match, specify one. For example, to target Cursor, use the same option for every command.

```sh
python3 patch.py status --extensions-dir ~/.cursor/extensions
python3 patch.py apply --extensions-dir ~/.cursor/extensions
python3 patch.py restore --extensions-dir ~/.cursor/extensions
```

For a specific version, pass `--extension` followed by the exact extension directory containing its `package.json`. For remote development, check where the extension is installed first. Each installation is independent.

## Customization and updates

Edit `typography.css`, run `apply` again, and reload. The script discovers generated class names from the installed CSS, substitutes them into the template, and appends one marked block. Reapplying replaces that block without duplicating it.

Before writing, the script saves the original stylesheet and installation metadata under `backups/<sha256>/`. It replaces the stylesheet atomically. Restore removes the marked block while preserving the preceding CSS. Keep backups and generated previews private. They can contain upstream assets and installation paths.

Extension updates can overwrite the patch. Check `status` after updating and reapply as needed. There is no automatic updater. Status detects patch markers and checks the Markdown selector. It does not verify every layout rule or confirm what a running webview displays.

The patch relies on internal CSS that can change across releases. If selector checks fail or patch markers are malformed, stop and review the installed version before making changes. If you see rendering issues, restore the original styling and reload before troubleshooting.
