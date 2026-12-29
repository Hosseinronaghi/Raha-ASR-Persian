# Raha Voice 0.4.0

Run the following from the repository root with Python 3.

    python3 release/restore.py

The Android APK and Windows x64 EXE will appear in release/dist. This works offline. The source checkout contains the common model files exactly once. The two compressed deltas supply the remaining bytes of the original packages. The script checks all asset lengths and the final SHA-256 values before writing the packages. It requires no signing key and preserves the original APK signing block.

The APK is signed with the same Android certificate as 0.3.0. The Windows WebView2 program has no Authenticode signature. See [verification](../app/tests/package-verification.txt) and the [Persian QA report](../app/QA-FA.md).
