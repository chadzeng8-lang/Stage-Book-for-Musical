# Development and packaging (web only)

Stagebook uses plain JavaScript, CSS and HTML. Python builds a single offline HTML application. No frontend packages, server or online assets are required at runtime. This tree ships the web edition only; the UI is fixed to Simplified Chinese.

## Build and check

Use Python 3.10+ and Node.js 24. The release preparation was checked with Python 3.14.5 and Node.js 24.19.0.

```sh
python3 build.py
node scripts/check.cjs
```

Open `dist/走台本.html` after building. Edit `src`, not the generated HTML. The build emits `Stagebook-dev-bundle.zip` for development; use the neat package below for releases.

## Source layout

- `core.js`: data, geometry and time semantics.
- `app.js` and `human.js`: application state, stage interaction and actor editing.
- `timeline.js` and `editing.js`: clips, shortcuts, context menus and path points.
- `audio.js` and `lyrics.js`: media state and persistent lyric editing.
- `practice.js` and `practice.css`: lyric-focused singing, personal roles, explicit attribution and pickup loops.
- `rehearsal.js`: edition labels, optional production history and selected rehearsal notes sheets.
- `io.js`: folder access, ZIPs, embedded audio and draft recovery.
- `i18n.js` and `locales/help.zh-CN.txt`: fixed Simplified Chinese UI helpers and help text.
- `index.html` and `style.css`: base layout and controls.
- `design.css` and `appearance.js`: the visual system, responsive workspace and browser-only appearance preference.

Application version 9.3.0 is separate from the production data format, which remains `stagebook-library` version 1.

## Interface language

The UI is locked to Simplified Chinese. `tr` and the `ui` template tag keep numbered placeholders and insert production names, lyric text and notes as opaque values. Do not add translation catalogs or a language selector.

## Release packaging

```sh
python3 package_show.py dist release-build Stagebook-v10.1.0-offline.zip --neat
python3 validate.py release-build/演出资料
```

The output folder must be new or empty. Preserve the source data. Offline packages contain “Stagebook.html” / “走台本.html” and “演出资料”. The corresponding source archive in its technical folder includes LICENSE. The full GPL text is also embedded in the HTML and preserved by subsequent app exports.

Distribute the complete corresponding source as `Stagebook-v10.1.0-source.zip` alongside the offline asset. Include source, build scripts, generic examples, documentation and license; exclude generated output and private production material.

## Verification limits

The automated suites cover geometry, timing, media state, file round trips, lyrics, playback context, editing, deletion continuity and localization. Audio readiness is simulated; byte-preserving round trips do not replace real browser decoding or listening.

For interface changes, use your own independent test browser. Exercise seek, insert, drag, notes, independent timing, deletion, Undo/Redo, export and reopen. Do not use someone else's working session.

Production manifests may contain an optional `workspace` object with `showId` and `songId`, used only to reopen the selected production and song. Older packages without it remain supported; production content and timing format remain version 1.


## History and media compatibility

The optional handoff, version and rehearsal-list metadata is defined in AI-GUIDE.md and the generated schema. Version snapshots contain full song objects and cannot contain recursive history. Do not duplicate the source text of a shared note. Keep schemas, normalization, file serializers and the portable validator consistent when adding fields.

ZIP files do not preserve Blob MIME types. Mark extracted MP3s as audio/mpeg, and normalize untyped resources before creating playback URLs. The strict-MIME media test rejects an untyped Blob instead of silently accepting it. Imported media is retained in pending assets so the existing recovery-draft writer can store it. Actual browser decoding and listening remain separate checks.

Release HTML embeds its corresponding source archive. Its capsule identifies the source ZIP filename; subsequent exports keep it in the technical folder. Older capsules without a name retain the legacy filename. The offline application bundles a generic demo. The separately downloadable Hamilton production library is a production package with its own media.


Media support: `media.js` handles step attachments and local processing; `video-export.js` records the SVG stage with a lyric lookahead footer. The native browser handles image/video encoding; no upload service or online media API is used. For a distributed package, pass `--source-archive PATH` to `package_show.py` to carry the matching corresponding source in both the HTML and technical files. Reference clips have a 120-second limit; rehearsal exports do not.

For a large local library, pass `--linked-assets` to keep audio/video bytes out of the entry HTML. Each generated local media script is loaded on demand, including when the folder is opened directly. The original media files remain available for package import. Preserve the entire folder; the entry HTML alone is not a standalone copy in this mode. In-app saves/exports use this layout automatically above 8 MiB of media. Legacy self-contained HTML files remain readable.
