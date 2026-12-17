# Privacy and spending

## Local processing

Local preview extracts text or transcribes audio on the Mac. It does not use the OpenAI API or retrieve an API key. No analytics service is configured. Installation contacts PyPI. Models and the optional reference sample are separate downloads.

The extension stores original dialogue in a separate reusable segment cache and also retains the source with translated segments. Clearing both removes both cached copies. The original export mode saves an SRT or reuses the selected external SRT. Fast mode can save three language variants beside the video by default. The per-film SQLite ledger in OpenAISubs/Library5 stores a hash derived from the file path, size and modification time, glossary entries, settings, token counts, request status and outstanding cost estimates. New film labels use a short hash. The current title is visible in the window. Previous versions may have retained filenames and session files. An upgrade does not erase those records.

New local cache directories are restricted to the current user. Cache contents are not encrypted by the app. Other programs running as the same user may be able to read them. A temporary session may include playback position, media path, dialogue and output path. The helper removes the media descriptor after reading it and attempts to remove session text on exit. A crash can leave data behind. Finished subtitles saved beside the video may be shared by a synchronized or network folder.

Automatic cleanup is off by default. You can move eligible cache entries to the Trash in 本地缓存. This does not remove exported subtitles, the usage ledger, the glossary or credentials. To remove local records, quit VLC and remove only the corresponding extension data that you intend to discard. Removing the ledger also resets spending history. Remove saved keys separately in Keychain Access under VLC OpenAI Subtitles.

## Online translation

When you explicitly request translation, the helper submits dialogue, up to eight previous entries with available translations, the film glossary and translation instructions to the OpenAI Chat Completions endpoint. The audio, video and media path are not included as separate request fields. Check the chosen subtitle file and glossary before sending them. Text can itself contain personal information. Only use material you are authorized to process.

Credentials are supplied at runtime. Optional storage uses macOS Keychain. The API key is used in an HTTPS authorization header. It is not intended for log files or the usage database. Requests set store to false. This setting does not guarantee zero retention. Consult [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data) for current policies.

## Local estimates

The per-film guard reserves a conservative amount for the encoded request, extra formatting allowance and up to 2,048 completion tokens. Concurrent attempts reserve funds in a shared SQLite transaction. A confirmed result replaces the reservation with usage. Uncertain outcomes retain the reservation to reduce accidental repeat spending. The guard limits the installation to 60 attempts per rolling minute and caps the request and response sizes.

The built-in estimate uses US$0.40 per million input tokens, US$0.10 per million cached input tokens and US$1.60 per million output tokens for GPT-4.1 mini. Check [current pricing](https://developers.openai.com/api/docs/pricing). This guard is not a provider billing limit. The same film can receive a new identity after moving or changing it. Other devices, copies of the extension, a reset ledger, changed prices and other uses of a key are outside the guard. Check the provider dashboard for actual charges.
