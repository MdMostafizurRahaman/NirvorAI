# NirvorAI | Offline research pilot

## Android ফোনে শুরু করো

[APK](NirvorAI.apk) · [ইনস্টল, বাংলা ভয়েস, সীমাবদ্ধতা ও পরীক্ষার ফল](ANDROID_BN.md) · [৪০৫টি ভিডিওর গ্যালারি](Video-Preview/index.html)

## Video pilot চালাও

**[Test-Live.cmd](Test-Live.cmd)** খুলে Enter চাপলে bundled video-তে MobileCLIP-এর কাজ চেনার demo চলবে। নিজের ভিডিও বা camera-র জন্য ইংরেজি সম্ভাব্য বর্ণনার তালিকা দাও। **[Test-Video.cmd](Test-Video.cmd)** দিয়ে ধীর SmolVLM2 video QA-র option bias পরীক্ষা করা যায়। কোনো মডেলের অনুমানকে চলাচলের নির্দেশ হিসেবে ব্যবহার কোরো না।

[সর্বশেষ পরীক্ষার ফল](VIDEO_RESULTS_BN.md) · [চালানোর ধাপ ও পদ্ধতি](VIDEO_TEST_BN.md) · [প্রাথমিক পরিকল্পনা](IMPLEMENTATION_PLAN_BN.md)

নিচে আগের single-image pilot ও detector-only diagnostic সংরক্ষিত আছে।

**প্রথমে পড়ো** — [Multimodal ও live video বিশ্লেষণ](STREAMING_REVIEW_BN.md)। নিচের detector এবং single-image VQA ফল আলাদা pilot। Live model ও latency target এখনও পরীক্ষাধীন।

[বাংলা literature review ও ১৮ মাসের পরিকল্পনা](RESEARCH_BN.md) · [মাপা trace](smoke-results.jsonl)

## Live object detection | ১৫ ডিসেম্বর ২০২৬ আপডেট

লাইভ ব্যবহারে fast.py চালাও। একবার মডেল লোড করে একই session-এ পরের frame পাঠায়। আগের ask.py শুধু আলাদা VLM experiment। fast.py কোনো VLM call করে না।

~~~powershell
Set-Location D:\NirvorAI
$env:PYTHONUTF8 = "1"
$py = ".\.venv\Scripts\python.exe"
& $py fast.py sample.png --target cat
& $py fast.py sample.png --runs 150
& $py fast.py --camera 0
~~~

ক্যামেরা চালালে Ctrl+C দিয়ে বন্ধ করো। কোনো frame save করে না। প্রতি frame বিশ্লেষণ করে, টার্মিনালে সর্বোচ্চ প্রতি অর্ধ সেকেন্ডে একবার বাংলা লেখা দেখায়। ফ্রেমের বাম/মাঝ/ডান অবস্থান জানায়। এটি গভীরতা বা নিরাপদ রাস্তা নির্ধারণ করে না। --target cat বা --target dog দিয়ে নির্দিষ্ট বস্তু খুঁজতে পারো। শনাক্ত না হওয়া অনুপস্থিতির প্রমাণ নয়।

**CPU benchmark** · i5-1155G7, ONNX Runtime CPU, YOLOX-Nano FP32 416×416, confidence 0.35, NMS 0.45। একই decoded sample.png, ৫ warm-up বাদ দিয়ে ১৫০ run। Resize, model, box decoding, NMS ও বাংলা text formatting অন্তর্ভুক্ত। Python startup, model load, disk, capture, display ও speech বাদ।

| Threads | Mean ms | p95 ms | ফল |
|---|---:|---:|---|
| 1 | 16.97 | 23.51 | [trace](fast-1.json) |
| 2 | 10.93 | 11.88 | [trace](fast-2.json) |
| 4 (default) | 8.88 | 11.07 | [trace](fast-4.json) |

৪ থ্রেডে session তৈরি 43.99 ms এবং প্রথম frame 30.69 ms। [আলাদা size test](fast-sizes.json) চালাতে bench_fast.py ব্যবহার করো। একই ছবি stretch করে input size বদলানো হয়েছে, model input অপরিবর্তিত। 640×480, 1280×720 ও 1920×1080-এ p95 যথাক্রমে 11.75, 20.27 ও 19.27 ms। এগুলো live camera বা ভিন্ন scene-এর ফল নয়। দুই বিড়াল ঠিক চিনেছে, রিমোট বাদ গেছে, একই স্থানে bed ও couch বলেছে। বাস্তব ক্যামেরা পরীক্ষা বাকি।

নতুন setup-এ requirements.txt ইনস্টলের পর [official model](https://github.com/Megvii-BaseDetection/YOLOX/tree/main/demo/ONNXRuntime) একবার নাও। এই workspace-এ আছে।

~~~powershell
New-Item -ItemType Directory -Force models
Invoke-WebRequest 'https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx' -OutFile models/yolox_nano.onnx
Get-FileHash models/yolox_nano.onnx
~~~

SHA256 C789161ED43C8269FCD4E67C67EEEB4E80C622DA2EB296A20BC6007BD18A0B7D

## বিস্তারিত প্রশ্নের জন্য VLM experiment

এই কম্পিউটারে project-local .venv এবং models/smol256 তৈরি আছে। PowerShell-এ নিচের কমান্ড চালাও। শুধু ইংরেজিতে ছবিতে কী আছে সংক্রান্ত yes/no প্রশ্ন দাও। বাংলা text output পাওয়া যাবে। এটি পরীক্ষামূলক। চলাচলের সিদ্ধান্তের জন্য নয়।

~~~powershell
Set-Location D:\NirvorAI
$env:PYTHONUTF8 = "1"
$py = ".\.venv\Scripts\python.exe"
& $py ask.py sample.png "Is there a dog in the image?"
& $py ask.py sample.png "Is there a cat in the image?" --low-only
& $py -m unittest -v
~~~

ছবি বদলাতে sample.png-এর জায়গায় স্থানীয় ছবির path দাও। অনিশ্চিত হলে আবার ছবি তুলতে বলবে। Report ছাড়া retry threshold 0.90, answer floor 0.85, minimum Yes/No mass 0.5 উদাহরণমাত্র। Score সঠিকতার নিশ্চয়তা নয়। Test-এ নেওয়ার আগে thresholds স্থির করো।

## প্রথম CPU run

[COCO example](https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/coco_sample.png)-এর একই ছবিতে cat, dog, remote control, car নিয়ে চারটি প্রশ্ন। প্রতি mode-এ একটি warm-up। Frozen SmolVLM-256M-Instruct, revision d039ab0d4b9311b617e8ffec1d06c8464364aeb3, Torch CPU FP32, 4 threads, batch 1। Prompt processing থেকে first-token binary score পর্যন্ত সময়। Disk read, model load ও speech বাদ।

| Mode | Visual tokens/query | সঠিক উত্তর | গড় সময় |
|---|---:|---:|---:|
| 512 | 64 | 3/4 | 2.33 s |
| 1024 | 320 | 4/4 | 8.86 s |
| Default processor | 832 | 4/4 | 20.95 s |
| উদাহরণ 0.90 threshold replay | 224 গড় | 4/4 | 6.31 s |

শেষ সারি হলো trace থেকে হিসাব। dog ও car আবার দেখা হয়েছে। dog-এর ভুল ঠিক হয়েছে, car আগেই ঠিক ছিল। Gate overhead ধরা হয়নি। Windows process peak working set 2164 MiB, সব mode একসঙ্গে। এক ছবির ফল থেকে সাধারণ accuracy বা speedup দাবি করা যাবে না। Smoke split-এ calibration ইচ্ছাকৃতভাবে বন্ধ।

## গবেষণার run

[Official POPE](https://github.com/RUCAIBox/POPE) থেকে একটি annotation variant ও সংশ্লিষ্ট local COCO val2014 images ব্যবহার করো। এই dataset workspace-এ নেই। নিচে data folder-এর উদাহরণ। সম্পূর্ণ paired collection দীর্ঘ হবে। প্রথমে run-time estimate-এর জন্য ছোট dev manifest নাও। Existing trace overwrite হয় না।

~~~powershell
& $py vision.py smoke.jsonl repeat.jsonl --default
& $py prepare_pope.py data/coco_pope_random.json data/val2014 pilot.jsonl
& $py vision.py pilot.jsonl paired.jsonl --default
& $py evaluate.py paired.jsonl --budget 0.25 | Set-Content -Encoding utf8 report.json
& $py ask.py sample.png "Is there a dog in the image?" --report report.json --rule gain
~~~

নিজের manifest-এ প্রতি লাইনে একটি JSON object। image path manifest-এর relative। id unique, group একই দৃশ্য/ব্যক্তির জন্য একই। label 1 = yes, 0 = no। cal, dev ও test তিনটি split লাগবে। POPE converter filename hash দিয়ে আনুমানিক 40/20/40 ভাগ করে। ব্যক্তিগত ডেটার group নিজে নির্ধারণ করো।

~~~json
{"id":"q001","group":"scene01","image":"images/01.jpg","question":"Is there a cup in the image?","label":1,"split":"cal"}
~~~

vision.py সব mode মাপে। --default বাদ দিলে শুধু low ও high। evaluate.py matched retry count random baseline-সহ paired replay চালায়। Report-এর accuracy forced binary, ask.py-এর abstention এতে নেই। Model, prompt বা precision বদলালে পুরোনো report ব্যবহার কোরো না। Test metrics দেখে budget বাছাই কোরো না। ask.py শুধু দরকার হলে দ্বিতীয় inference চালায়। camera, ASR, TTS, range sensor ও free-form caption এখনও যুক্ত হয়নি।

## নতুন Windows মেশিনে

Python 3.12 x64 দিয়ে নিচের এককালীন setup-এ internet লাগবে। তারপর local files দিয়ে inference চলে। sample.png উপরের COCO example থেকে নাও।

~~~powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py fetch.py
~~~


