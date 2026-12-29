#!/usr/bin/env python3
"""CSS-only Claude Code patch. Python 3.9+, standard library only."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent
START = '\n/* good-claude-code:start */\n'
END = '/* good-claude-code:end */\n'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def original(data):
    text = data.decode('utf-8')
    if START not in text and END not in text:
        return data
    if text.count(START) != 1 or text.count(END) != 1 or not text.endswith(END):
        raise ValueError('Unexpected patch markers; refusing to change this file.')
    return text.split(START)[0].encode('utf-8')


def selectors(data):
    text = data.decode('utf-8')
    # Identify the Markdown component by its paragraph rule, then corroborate
    # against its code block and list rules. Never guess a hashed class name.
    candidates = re.findall(r'\.(root_[\w-]+) p\{([^{}]+)\}', text)
    candidates = [name for name, body in candidates if 'white-space:pre-wrap' in body]
    if len(candidates) != 1:
        raise ValueError('Markdown selector changed; review this Claude Code version first.')
    root = candidates[0]
    block = 'codeBlockWrapper_' + root[len('root_'):]
    if f'.{root} pre code' not in text or f'.{root} ol' not in text or f'.{block}' not in text:
        raise ValueError('Markdown structure changed; refusing to patch.')
    return '.' + root, '.' + block


def rules(data):
    root, block = selectors(data)
    css = (HERE / 'typography.css').read_text()
    css = css.replace('__ROOT__', root).replace('__CODE_BLOCK__', block)
    source = data.decode('utf-8')
    messages = re.findall(r'\.(messagesContainer_[\w-]+)\{', source)
    wrappers = re.findall(r'\.(inputWrapper_[\w-]+)\{width:100%;max-width:', source)
    if len(messages) != 1 or len(wrappers) != 1:
        raise ValueError('Chat layout changed; review selectors before applying.')
    suffix = messages[0].removeprefix('messagesContainer_')
    mapping = {
        '__MESSAGES__': messages[0], '__COMPOSER__': 'inputContainer_' + suffix,
        '__TIMELINE__': 'timelineMessage_' + suffix,
        '__PERMISSIONS__': 'permissionsContainer_' + suffix,
        '__INPUT_WRAPPER__': wrappers[0],
    }
    for token, name in mapping.items():
        if '.' + name + '{' not in source:
            raise ValueError('Missing chat layout anchor: ' + name)
        css = css.replace(token, '.' + name)
    return css


def atomic_write(path, data):
    mode = path.stat().st_mode & 0o777
    fd, tmp = tempfile.mkstemp(prefix='.good-claude-code-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def locate(args):
    if args.extension:
        path = Path(args.extension).expanduser().resolve()
        manifest = json.loads((path / 'package.json').read_text())
        if manifest.get('publisher', '').lower() != 'anthropic' or manifest.get('name') != 'claude-code':
            raise ValueError('That directory is not the official Anthropic Claude Code extension.')
        return path
    roots = [Path(args.extensions_dir).expanduser()] if args.extensions_dir else [
        Path.home() / name / 'extensions' for name in
        ('.vscode', '.cursor', '.vscode-server', '.cursor-server', '.vscode-server-insiders')]
    found = []
    for root in roots:
        obsolete = json.loads((root / '.obsolete').read_text()) if (root / '.obsolete').exists() else {}
        valid = []
        for path in root.glob('anthropic.claude-code-*'):
            if obsolete.get(path.name) or not (path / 'webview/index.css').is_file():
                continue
            manifest = json.loads((path / 'package.json').read_text())
            if manifest.get('publisher', '').lower() != 'anthropic' or manifest.get('name') != 'claude-code':
                continue
            version = tuple(int(v) for v in manifest['version'].split('.'))
            valid.append((version, path))
        if valid:
            found.append(max(valid, key=lambda pair: pair[0])[1])
    if len(found) != 1:
        raise ValueError('Choose one install with --extension or --extensions-dir. Candidates: ' + ', '.join(map(str, found)))
    return found[0]


def preview(base, destination):
    root, block = selectors(base)
    sample = f'''<h2>A more readable Claude Code</h2>
<p>The agent should be easy to read while you work. This preview uses your installed Claude stylesheet, with the new typography applied only on the right.</p>
<p>Paragraphs have room to breathe. Longer explanations stay comfortable, and <strong>important details</strong> remain distinct from <code>inline_code()</code>.</p>
<h3>A concrete implementation</h3><ul><li>Keep the official extension and subscription login.</li><li>Adjust typography with a small stylesheet.<p>Nested paragraphs stay compact enough to scan.</p></li><li>Restore the original bytes whenever needed.</li></ul>
<div class="{block[1:]}"><pre><code>def readable(message):\n    return message.strip()\n\nprint(readable("Hello, Claude"))</code></pre></div>
<blockquote>Spacing should make the content easier to understand.</blockquote>
<p>A final paragraph, with a <a href="#">sample link</a>, and a table:</p>
<table><tr><th>Setting</th><th>Value</th></tr><tr><td>Prose size</td><td>14px</td></tr><tr><td>Line height</td><td>22px</td></tr></table>'''
    # Scope the override for a before/after fixture, never load extension JS.
    adjusted = rules(base).replace(root, '.after ' + root)
    document = '''<!doctype html><meta charset="utf-8"><title>Good Claude Code — typography preview</title><style>'''
    document += base.decode().replace('</style', '<\\/style')
    document += '''\nbody{--vscode-font-family:system-ui,sans-serif;--app-monospace-font-family:ui-monospace,monospace;--app-primary-foreground:#dedbd5;--app-code-background:#171717;--app-inline-code-background:#323232;--app-inline-code-foreground:#e9cba7;--app-input-border:#444;background:#202020;color:#dedbd5;margin:0;padding:32px;font:13px/1.4 system-ui}main{display:grid;grid-template-columns:1fr 1fr;gap:40px;max-width:1200px;margin:auto}section{min-width:0}header{font:12px system-ui;text-transform:uppercase;letter-spacing:.1em;color:#aaa;margin-bottom:24px}a{color:#a7c7ef}@media(max-width:750px){main{grid-template-columns:1fr}}\n'''
    document += adjusted + '</style><main>'
    for label, cls in [('Original typography', 'before'), ('Good Claude Code', 'after')]:
        document += f'<section class="{cls}"><header>{html.escape(label)}</header><article class="{root[1:]}">{sample}</article></section>'
    document += '</main>'
    destination.write_text(document)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['status', 'apply', 'restore', 'preview'])
    parser.add_argument('--extension', help='Exact installed extension directory')
    parser.add_argument('--extensions-dir', help='VS Code/Cursor extensions root')
    args = parser.parse_args()
    ext = locate(args)
    target = ext / 'webview/index.css'
    current = target.read_bytes()
    base = original(current)
    print('Target:', ext)
    if args.command == 'status':
        print('Patched:', base != current)
        print('Markdown selector:', selectors(base)[0])
    elif args.command == 'preview':
        output = HERE / 'preview.html'
        preview(base, output)
        print('Preview:', output)
    elif args.command == 'apply':
        updated = base + START.encode() + rules(base).encode() + END.encode()
        if updated == current:
            print('Already up to date. No changes.')
            return
        backup = HERE / 'backups' / digest(base)
        backup.mkdir(parents=True, exist_ok=True)
        saved = backup / 'index.css'
        if saved.exists() and saved.read_bytes() != base:
            raise ValueError('Backup checksum mismatch; refusing to proceed.')
        if not saved.exists():
            saved.write_bytes(base)
            (backup / 'metadata.json').write_text(json.dumps({'extension': str(ext), 'sha256': digest(base)}, indent=2))
        if target.read_bytes() != current:
            raise ValueError('Stylesheet changed during patch; retry after the update finishes.')
        atomic_write(target, updated)
        print('Applied CSS only. Reload the Claude webview or editor window to see it.')
    else:
        if current == base:
            print('No patch to restore.')
            return
        if target.read_bytes() != current:
            raise ValueError('Stylesheet changed during restore; retry.')
        atomic_write(target, base)
        print('Removed only our appended CSS. Reload to see the original typography.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(str(error))
