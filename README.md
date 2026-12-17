# VLC OpenAI Subtitles

A VLC 3 extension for Apple Silicon Macs. Read a text track or transcribe a local audio track with Whisper, translate dialogue into Simplified Chinese, then reuse the finished SRT on later viewings. The SwiftUI controls are in Simplified Chinese.

**v0.6.0** starts in local preview mode. Online translation requires your own OpenAI API key and may incur charges. No keys, speech models, sample media or prebuilt apps are included.

> The online component uses GPT-4.1 mini. OpenAI lists January 14, 2027 as its [shutdown date](https://developers.openai.com/api/docs/deprecations). This release does not silently switch models. Offline transcription and export of complete caches are independent of this model.

## Install

Use macOS 14 or later, Apple Silicon, VLC 3, a native arm64 Python 3.12 and the Xcode Command Line Tools with Swift. Download the source installer from Releases and extract it. Quit VLC. From the extracted directory run the following command as your normal user.

```bash
python3.12 -IB install.py
```

If a previous installation exists, run `python3.12 -IB install.py --upgrade` instead. The installer builds and signs the SwiftUI helper locally, creates a separate Python environment, downloads hash-pinned wheels from PyPI, verifies imports and keeps the previous entry point and helper under a backup directory. Review the installer before running it. No administrator access or changes to Gatekeeper are required. This is a source distribution. The locally signed build has no Apple Developer ID or notarization.

The installed files live in the VLC user extension directory.

```bash
EXT="$HOME/Library/Application Support/org.videolan.vlc/lua/extensions"
D="$EXT/OpenAISubs"
```

The installer prints the new runtime location. Keep older runtimes if you want to roll back. To restore an earlier build, quit VLC, set aside the new OpenAI_Subtitles.lua and Studio6, and restore the corresponding items from the installer backup to their original locations. Backups may include private information from an older build.

## Choose a source

1. Open a local video in VLC. Choose OpenAI Subtitles from the extensions menu. Select an embedded text track or a matching SRT for the quickest start. Image based subtitles are not supported.
2. For speech, select the audio track and language. First obtain the CTranslate2 files from [the pinned Whisper Large V3 Turbo revision](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo/tree/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf). Put model.bin, tokenizer.json, vocabulary.json, preprocessor_config.json and config.json directly in `$D/TurboV4`. Run `python3.12 -IB install.py --verify-model` to check their SHA-256 digests. Model downloads are manual. The optional English Base profile also requires an existing local installation.
3. Use **本地试跑** to preview the source locally. **优先使用 GPU** requests Metal if supported by the installed CTranslate2 build. The app can fall back to CPU. The device indicator reports the active backend. The optional benchmark requires a separate reference sample.
4. Add preferred spellings in **影片词典** before translating. A different glossary selects a different translation cache. Pick **译 2 分钟** for a short translation, **实时翻译** to follow playback with up to about 120 seconds of lookahead, or **极速整片** to finish the whole film. Leave VLC and the helper open during processing.
5. A completed file is saved beside the video when possible. Existing files with different contents are preserved. A read only directory falls back to `$D/Saved Subtitles`. Select the track manually in VLC if necessary. **导出缓存** exports a complete cache without contacting OpenAI.

## Fast whole-film processing

* **仅提取原文** extracts or transcribes the whole source locally. It never requests a translation key. External SRT input is reused as the original. Audio and embedded tracks produce a separate original subtitle file.
* **极速整片** starts near the playhead, fills the rest of the film and wraps around for skipped sections. The first speech batch is small. Subsequent audio windows span up to 30 seconds, with padding at the boundaries. A continuous decoder retains the overlap and reopens after a seek. Files with a text source skip speech recognition.
* The default is three parallel translation batches. Select one for more consistent translated context, two or three for throughput. Batches contain up to 24 lines and adjust for length. Previously translated context may be unavailable during parallel work, in which case the preceding source text is provided. Save recurring names in the glossary. Parallel requests can finish out of order. The extension writes results by original cue identity and time.
* Original segments have their own cache. Keep the same media, track and transcription language to reuse them after a glossary or translation model change. Matching v0.5 translation segments are reused. Retain the original automatic language selection to resume an automatic language job. Changing the recognition language can trigger transcription again.
* The selected viewing format gets the plain video filename for VLC autoload when free. With both language tracks selected, a Japanese speech track can produce Movie.ja.srt, Movie.zh.srt and Movie.srt (bilingual). With Chinese selected, Movie.srt is Chinese and the other version is Movie.bilingual.srt. Unknown source languages use .original.srt. Different files are never overwritten. Turn off the extra output toggle to keep only the chosen viewing format. Original and translated caches can be cleared independently.
* The installer deploys the helper into Studio6. A prior Studio5 folder can stay in place. To return to v0.5, restore its Lua entry and keep its prior runtime available.

## Spending and privacy

The per-film estimate starts at US$1. The picker also offers cache only, US$0.25, US$0.50, US$2, US$5 and US$10. The selected limit applies to this run. Accumulated usage and unconfirmed reservations persist locally for the film across restarts, tracks and glossaries. Limits are checked before each attempt, including retries. The guard uses conservative request estimates and can pause early. A timeout can leave a reservation outstanding. See [privacy and costs](PRIVACY.md) for the scope and limitations.

## Verify the source

Run the following commands in a Git checkout using Python 3.12. The offline suite uses synthetic data and simulated translation replies. Set RUNTIME to the runtime directory printed by the installer.

```bash
set -e
python3.12 -IB scan.py --history
for t in review recovery test_pipeline test_export management bridge_test test_security test_fast
do
    "$RUNTIME/bin/python3" -IB "Tests/$t.py"
done
```

Optional checks use VLC under Applications, a LuaJIT 5.1 library from IINA or LUA51_DYLIB, and an installation with Turbo and the separate test sample.

```bash
"$RUNTIME/bin/python3" -IB Tests/test_playback.py
"$RUNTIME/bin/python3" -IB Tests/test_lua.py
D="$D" "$RUNTIME/bin/python3" -IB Tests/warm_test.py
```

See [security](SECURITY.md), [component credits](THIRD_PARTY.md) and the [MIT license](LICENSE). This project is independent of VideoLAN and OpenAI.
