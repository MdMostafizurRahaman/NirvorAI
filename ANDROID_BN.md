# NirvorAI ০.৪.০ | হাত না লাগিয়ে ব্যবহার

[Android ARM64 APK](NirvorAI-0.4.0.apk) · [ক্যামেরা ও মাইকের কোড](android/src/Main.java) · [প্যাকেজ পরীক্ষা](results/apk-audit.json)

আগের ০.৩.০-এর ওপর Update করো। অ্যাপ খুললে প্রথমবার Android-এর ক্যামেরা ও মাইক অনুমতি দাও। স্ক্রিনের পুরোটা ক্যামেরা। নিচের লেখায় পরীক্ষার জন্য শনাক্ত বস্তু, সময় ও উত্তর দেখা যায়। অ্যাপ সামনে থাকলেই ক্যামেরা ও মাইক ব্যবহার করে। কোনো ইন্টারনেট অনুমতি নেই। অ্যাপের নিজস্ব কোড অডিও ও ভিডিও ফাইলে রাখে না।

- দুই সাম্প্রতিক ফ্রেমে একই বস্তু মিললে নিজে বলবে। স্ক্রিনের যেকোনো জায়গায় দুবার চাপলে আবার সামনের দৃশ্য বলবে। বস্তু না মিললে ইংরেজি লেখা খুঁজবে।
- “সামনে কী আছে”, “কোন জায়গা”, “লেখা পড়ো”, “আবার বলো” ও “বন্ধ করো” বলার চেষ্টা করো। শেষ কমান্ডে ক্যামেরা ও মাইক বন্ধ হয়। দুবার চাপলে আবার চলে। অ্যাপ বন্ধ করলেও ক্যামেরা ও মাইক ছাড়ে।
- ছোট লেখায় আলো দাও, সোজা ও স্থির রাখো। বানান ভুল হতে পারে। ওষুধ, ডোজ বা নিরাপদ চলাচলের সিদ্ধান্ত এই অ্যাপের ওপর ছেড়ো না।
- ক্যামেরা না খুললে Camera2 থেকে Camera1 স্বয়ংক্রিয়ভাবে চেষ্টা করে। অনুমতি বন্ধ থাকলে ফোনের Settings থেকে NirvorAI-এর Camera ও Microphone চালু করে অ্যাপ আবার খোলো।
- নিজের অডিও চলাকালীন কমান্ড বুঝতে ফোনের echo cancellation দরকার। সমস্যা হলে বলা শেষ হওয়ার পর প্রশ্ন করো। ফোনে বাংলা মডেল না থাকলে জটিল প্রশ্নের উত্তর সীমিত। অপরিচিত কণ্ঠ বা শব্দে ভুল শুরু হতে পারে।

## গবেষণা ও সীমা

- YOLOX-Nano একই শ্রেণি ও দিকে পরপর দুবার অন্তত ০.৭ স্কোর দিলে, আগের দৃশ্যে অতিরিক্ত কোনো বস্তু না থাকলে এবং ১৬×১৬ উজ্জ্বলতার গ্রিডে গড় পরিবর্তন ৮-এর নিচে থাকলে সর্বোচ্চ ৬০০ ms-এর কম সময় আগের MobileCLIP-S0 জায়গার ফল ব্যবহার করে। অন্যথায় নতুন বিশ্লেষণ হয়। স্কোর সম্ভাবনার নিশ্চয়তা দেয় না। PP-OCRv4 আলাদা থ্রেডে চলে। [OCR মডেলের নোটিশ](android/assets/OCR_LICENSES.md)।
- ওজন সংরক্ষণে ৮ ও ১৬ বিট মিশিয়ে ব্যবহার করা হয়েছে। মডেল লোডে ভাসমান দশমিকে ফেরে। APK ছোট হওয়ার অনুপাতে RAM কমার দাবি নেই। ABI শুধু arm64-v8a।
- [ডেস্কটপ গতি](results/desktop-speed.txt) পরীক্ষায় COCO128-এর প্রথম ১০টি স্থির ছবি প্রতিটি ১০ বার। ১০০ ফ্রেমে ৪২টি MobileCLIP কল বেঁচেছে। median ৬৮.৬ থেকে ৬২.১ ms, p95 ৮২.৬ থেকে ৭৬.২ ms। ফোনের ক্যামেরা, OCR, শব্দ বা পুরো কথোপকথনের সময় এর মধ্যে নেই। ফোনে ফ্রেম সময় ও ২০টি ফলের পর p95 নিচে দেখা যায়।
- [COCO128](results/android-coco.json) ছবিতে শ্রেণি উপস্থিতির precision ৮৯.৪%, recall ৫১.১%। আগের বিল্ডে ৯০.৩% ও ৫১.৪%। [অতিরিক্ত পরীক্ষা](results/reading.json) তে Fashion-MNIST-এর ১৯৬টি পোশাকের ১৭৭টি, ৭৭টি জুতার ৬৭টি মিলেছে। কৃত্রিম লেখা স্বয়ংক্রিয়ভাবে ২৯/৩২, বেশি রেজোলিউশনে ৩১/৩২, কাত ও ঝাপসাসহ ৩১/৩৬। বাদ দেওয়া [৮-বিট পরীক্ষায়](results/rejected-int8.json) বেশি রেজোলিউশনে মাত্র ১৭/৩২।
- [ভয়েস পরীক্ষা](results/android-checks.txt) তে স্থানীয় VAD ও MFCC-DTW পাঁচটি কমান্ডের ১৫টি আলাদা কৃত্রিম নমুনার গতি ও শব্দের মাত্রা বদলে ১৩৫টি পরীক্ষা করেছে। ১৩০টি ঠিক, পাঁচটি উত্তর দেয়নি। পরীক্ষার কণ্ঠ ও রেফারেন্স একই TTS মডেলের। ১৬২টি একক অডিও ক্লিপ দিয়ে প্রতিধ্বনি ফিল্টার পরীক্ষা ও সমন্বয় করা হয়েছে। কথার ফাঁকে অপরিচিত শব্দকে প্রশ্ন মনে হতে পারে। অতিরিক্ত প্রশ্নের জন্য Android 13+ এ [ইনস্টল করা ভাষা](https://developer.android.com/reference/android/speech/RecognitionSupport#getInstalledOnDeviceLanguages()) পাওয়া গেলে [অডিও ইনপুট](https://developer.android.com/reference/android/speech/RecognizerIntent#EXTRA_AUDIO_SOURCE) দিয়ে অন-ডিভাইস সেবা চেষ্টা করে। [প্রতিধ্বনি কমানোর সুবিধা](https://developer.android.com/reference/android/media/audiofx/AcousticEchoCanceler) ফোনভেদে বদলায়।
- Realme C25s-এ বাস্তব কণ্ঠ, TalkBack, ডাবল ট্যাপ, ক্যামেরা, তাপ, ব্যাটারি ও প্রতিক্রিয়ার সময় এখনও পরীক্ষা করা হয়নি। এটি সীমিত কমান্ডের গবেষণা সংস্করণ।

## ভিডিও ও source

[Video-Preview](Video-Preview) এর MP4-তে H.264 ভিডিও আর যেখানে মূল audio ছিল সেখানে MP3। VS Code থেকে MP4 খুলতে পারো। সমস্যা হলে [index.html](Video-Preview/index.html) ফাইলটি Edge বা Chrome-এ খোলো। ৪০৫টি ফাইলে ৫৮,৭৫৪টি frame ডিকোড হয়েছে। মূল AVI অপরিবর্তিত। [VS Code media support](https://code.visualstudio.com/api/extension-guides/webview#supported-media-formats)।

উপাদান — [YOLOX Nano](https://github.com/Megvii-BaseDetection/YOLOX), [MobileCLIP-S0](https://huggingface.co/Xenova/mobileclip_s0), [MMS Bengali](https://huggingface.co/facebook/mms-tts-ben) থেকে স্থানীয়ভাবে তৈরি audio, [ONNX Runtime](https://onnxruntime.ai/), [UCF101 subset](https://huggingface.co/datasets/sayakpaul/ucf101-subset)। MMS model-এর লাইসেন্স CC-BY-NC 4.0। প্রকাশ বা বাণিজ্যিক ব্যবহারের আগে model, generated asset ও dataset-এর শর্ত যাচাই করতে হবে।

### Build ও verification

মূল folder থেকে PowerShell-এ। এই PC-তে dependencies ও generated assets আগে থেকেই রয়েছে। Java 23, Android platform 35 ও Build Tools 35 ব্যবহার করা হয়েছে। Android Studio ছাড়াই aapt2, javac, D8, zipalign এবং apksigner দিয়ে APK বানানো হয়।

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py android/build.py
& $py android/audit.py
& $py android/read_audit.py
& $py android/speed.py
& $py android/package_audit.py
& $py -X utf8 -m unittest
~~~

নতুন environment-এ আগে মূল README-এর মডেল, COCO128, UCF101, Python dependencies এবং JDK লাগবে। তারপর android/setup.py, android/ort_update.py, android/speech_setup.py, android/reading_setup.py, android/extras.py, android/voices.py, android/prepare_assets.py, android/handsfree_assets.py সেই ক্রমে চালাও। ভিডিওর জন্য video_previews.py এবং gallery.py। Signing file ও password android/keys-এ আলাদা আছে। সেগুলো private রাখো, শেয়ার করবে না। একই app update করতে একই signing key লাগবে।
