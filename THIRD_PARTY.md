# Components and attribution

The MIT license in this repository covers the project's own source. This package does not include VLC, third party Python wheels, third party source trees, model weights, movie subtitles or audio samples. Upstream terms continue to apply to separately installed components.

* [VideoLAN VLC](https://www.videolan.org/vlc/) hosts the Lua extension. VLC is distributed separately.
* [VLC AutoSub](https://github.com/hmanshu-p/vlc-autosub) and [Subtitle Forge](https://github.com/VenimK/Subtitle-Forge) were design references. Both repositories identify MIT licenses. No source files from either project are bundled.
* [Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [CTranslate2](https://github.com/OpenNMT/CTranslate2) use MIT licenses. The model publisher identifies the separate [Turbo conversion](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo) as MIT.
* PyAV and NumPy use BSD family licenses with additional notices for bundled libraries. The installed wheels contain the applicable package notices, including those for FFmpeg. Keyring is MIT and certifi is MPL 2.0. See requirements.txt for the complete pinned dependency set and the individual distributions for their licenses.
* The optional diagnostic expects the Japanese sample 10020345318418093976.wav from [FLEURS](https://huggingface.co/datasets/google/fleurs), Conneau et al. (2022), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The reference file is renamed jp-test.wav, otherwise unchanged, and is not included.
* The OpenAI API is an independent, separately billed service subject to its provider terms.
