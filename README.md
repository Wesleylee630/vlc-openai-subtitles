# VLC OpenAI Subtitles

A macOS extension for VLC 3 that translates local video dialogue into Simplified Chinese. A SwiftUI panel controls the subtitle source, language, translation window, film glossary, usage estimates and cache. The interface is in Simplified Chinese.

Version 0.5.0. The repository contains source code and synthetic regression tests. Build the helper locally on Apple Silicon with macOS 14 or newer, Xcode Command Line Tools and Python 3.12.

## How it works

* Prefer embedded text tracks and matching SRT files for fast starts. For audio, select a track and use local Whisper Large V3 Turbo. Apple GPU support requires a CTranslate2 build with a working MPS backend. CPU inference is supported.
* Preview the source locally, translate two minutes, follow playback with a rolling window of about 120 seconds, or process the entire film. A seek changes the priority of pending work.
* Preserve overlapping dialogue. Checkpoint completed translations and retry unresolved IDs. Resume with the same source, language and glossary. A timed out request might already have been billed.
* Save an SRT beside the video when all segments are translated. Existing files with different contents are preserved. A read only location falls back to the extension's Saved Subtitles directory. Select the track manually in VLC if it is not chosen automatically.
* Keep automatic cleanup off by default. The optional retention settings apply to inactive segment caches and temporary sessions.

## Build and install

Quit VLC and back up any existing extension before replacing it. Run the commands from the repository root. The build creates a locally signed application inside the ignored build directory. The application is not notarized.

```bash
bash build.sh
EXT="$HOME/Library/Application Support/org.videolan.vlc/lua/extensions"
D="$EXT/OpenAISubs"
mkdir -p "$D/Studio5"
```

If upgrading an existing v0.4.3 installation, keep the existing virtual environment, model directory and compatible GPU libraries. For a fresh installation, create a dedicated environment first.

```bash
python3.12 -m venv "$D/venv"
"$D/venv/bin/python3" -m pip install -r requirements.txt
touch "$D/venv/complete"
```

For either installation, copy the extension and the built helper.

```bash
cp Install/Studio5/{engine,clock,ledger}.py "$D/Studio5/"
ditto Install/Studio5/Subtitles.app "$D/Studio5/Subtitles.app"
cp Install/OpenAI_Subtitles.lua "$EXT/"
```

Text tracks work without speech weights. To use the Turbo audio profile, place the CTranslate2 files from [faster-whisper-large-v3-turbo](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo/tree/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf) directly inside `$D/TurboV4`. The loader checks for model.bin (1,617,884,929 bytes), config.json, tokenizer.json, vocabulary.json and preprocessor_config.json. The optional benchmark requires a separate matching Japanese speech sample. Neither the model nor the speech sample is included.

Open a local video and start OpenAI Subtitles from the VLC extensions menu. Use 本地试跑 to check extraction or transcription first. A complete cached translation can be exported using 导出缓存 without a translation request.

## Data and billing

Translation uses the OpenAI API and may incur charges. Supply a key through the app at runtime. Saving it in macOS Keychain is optional. Never commit credentials. The translation request includes dialogue, up to eight previous translated entries and the selected glossary. Audio transcription runs locally. The optional English Base profile may fetch model weights on first use.

Files under OpenAISubs can contain media paths, dialogue, glossaries and usage counters. Keep that directory outside the repository. Use the in-app usage panel for estimates and check the provider's billing records for actual costs. A different glossary or changed input file can select a different cache.

## Offline checks

Use the dedicated Python environment. The main tests use temporary media and simulated translation responses.

```bash
set -e
for t in review recovery test_pipeline test_export management bridge_test
do
    "$D/venv/bin/python3" -IB "Tests/$t.py"
done
```

The playback test requires VLC in Applications. The Lua test uses LuaJIT from IINA or a Lua 5.1 compatible library specified by LUA51_DYLIB. The optional preloading test runs against the installed extension and requires its Turbo weights and reference speech sample.

```bash
"$D/venv/bin/python3" -IB Tests/test_playback.py
"$D/venv/bin/python3" -IB Tests/test_lua.py
D="$D" "$D/venv/bin/python3" -IB Tests/warm_test.py
```
