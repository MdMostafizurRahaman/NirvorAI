# Video pilot | পুনরায় পরীক্ষা

এই ফোল্ডারে setup করা আছে। Test-Video.cmd ডাবল ক্লিক করলে local test চলবে। Enter দিলে sample, অন্যথায় নিজের constant-FPS ভিডিওর path ও ইংরেজি yes/no প্রশ্ন দাও। 256 অথবা 500 বেছে নাও। মডেল ৪টি frame দুবার দেখে। উত্তর পাল্টালে বা score কম হলে “নিশ্চিত নই” দেখায়। Raw guess ভুল হতে পারে। একই অনুমান দুবার আসাও সত্যতার প্রমাণ নয়। কোনো camera নিজে থেকে চালু হয় না।

## Terminal

~~~powershell
Set-Location D:\NirvorAI
$env:PYTHONUTF8="1"
$py=".\.venv\Scripts\python.exe"
& $py try_video.py
& $py video_qa.py data/ucf/v_BandMarching_g21_c06.avi "Is there a marching band?" --frames 4 --model 256
& $py video_qa.py data/ucf/v_BandMarching_g21_c06.avi "Which is visible?" --choices "a marching band" "a baby" --until 2 --edge 512
& $py live_video.py --video data/ucf/v_BandMarching_g21_c06.avi --question "Is there a marching band?"
~~~

নিজের ক্যামেরায় পরীক্ষা করতে নিচের কমান্ড দাও। Ctrl+C দিয়ে বন্ধ করো।

~~~powershell
& $py live_video.py --camera 0 --question "Is there a chair?" --deadline-ms 1000
~~~

- video_qa.py বাধ্যতামূলকভাবে একটি option বেছে নেয়। এটি raw diagnostic। --until সেকেন্ড, fixed FPS-এ ফ্রেমের timestamp প্রথম ফ্রেম থেকে গণনা। variable frame rate বা live network stream এই sampler-এর জন্য উপযুক্ত নয়। --edge 256 পরীক্ষামূলকভাবে ১৬ visual token/frame, --edge 512 এ ৬৪। সময়ের metadata model processor-এ পূর্ণ সেকেন্ডে রূপান্তরিত হয়।
- live_video.py-তে foreground detector ও background video model একসঙ্গে চলে। ১২টি frame-এর RAM buffer, প্রায় ৪ sample/s, প্রতি প্রশ্নে ৪টি sampled frame। একবারে একটি inference। inference শেষ হওয়ার আগে আরেকটি request queue-তে জমে না। Camera timestamp হল read শেষের সময়। File replay-এর timestamp nominal FPS থেকে আসে। প্রাপ্ত ফলটি EOF-এ অপেক্ষা করে সংগ্রহ করে। পাওয়া ফল ১০০০ ms-এর বেশি পুরোনো হলে late। দৃশ্য কাটার heuristic trigger হলে scene_changed। score ০.৮ বা option mass ০.৫-এর নিচে uncertain। বাকিটা candidate। এই threshold-গুলো গবেষণার demo-র জন্য। বর্তমান সময়ে সত্যতা, safety বা guaranteed deadline নিশ্চিত করে না। কেবল local terminal output, ASR/TTS ও sensor এখনও যুক্ত হয়নি।
- Clip বা camera কোনোটি থেকেই নতুন frame file save হয় না। Benchmark-এ public clip ID ও scores লেখা হয়। নিজের private প্রশ্ন command line history-তে না রাখতে interactive test ব্যবহার করো।

## পরীক্ষার পদ্ধতি

প্রথমে validation ও test strategy স্থির করে raw trace রাখা হয়েছে। কম্পিউটারটি i5-1155G7, RAM প্রায় ৮ GB। Windows CPU-তে PyTorch FP32, ৪ thread, batch 1। ২৫৬M ও ৫০০M পরপর চলেছে। অন্যান্য process-এর জন্য timing বদলাতে পারে। Option order এবং resolution diagnostic-এর কারণ প্রথম validation-এ একই option বেছে নেওয়া। এগুলো exploratory। Test ফল দেখে নতুন নিয়ম বানালে পরের confirmatory run-এ নতুন held-out video চাই।

- [UCF101 subset](https://huggingface.co/datasets/sayakpaul/ucf101-subset) থেকে ১০ activity, ৩০ validation ও ৭৫ test। ৩০০ train clip-এ model fit করা হয়নি। Media decode audit-এ সব ৪০৫টি clip অন্তর্ভুক্ত। UCF-এর class+group নম্বর ধরে validation ও test overlap নেই। এই split দিয়ে foundation model pretraining overlap নির্ণয় করা যায় না। প্রতিটি clip-এর একটি activity class-এর ওপর ১০টি multiple-choice option তৈরি করা হয়েছে। এটি custom experiment। Official UCF101 score, assistive QA, yes/no প্রশ্নের accuracy বা Bangla voice test নয়।
- ১ frame মানে শেষ frame, ২ মানে শুরু ও শেষ, ৪ মানে শুরু থেকে শেষ পর্যন্ত সমান ব্যবধানে। একই প্রশ্ন, একই answer order। চতুর্থ run-এ ৪ frame-এর label list উল্টো ক্রমে। প্রতিটি clip-এ run order ঘোরানো হয়েছে। VLM-এ next-token A–J logits-এর space সহ ও ছাড়া variant একত্র করে score। Score হলো ঐ option-গুলোর মধ্যে conditional probability। Option mass আলাদাভাবে সংরক্ষিত। Processor ভিডিওতে BICUBIC ব্যবহার করেছে। Dataset-এর সব ফ্রেম ২৫৬×২৫৬ করে মডেলে দেওয়া হয়নি, কেবল নির্বাচিত frame যায়।
- SmolVLM2-এর ২৫৬ edge-এ low-cost configuration। Default ৫১২ edge আংশিক validation probe। Video input-এ ১৬ বা ৬৪ token/frame। প্রতি run-এর ms-এ prompt, preprocessing, model ও option scoring আছে। File decode, weight loading ও audio বাদ। Model load প্রতিবার process শুরুতে একবার। Adaptive replay-তে validation accuracy বেশি করে এমন cutoff নেওয়া হয়, dev retry সর্বোচ্চ ১/৩। Cost = one + retry হলে four। অন্যদিকে option bias analysis-এ প্রতিটি position-এর validation mean log probability বিয়োগ করে ranking। পদ্ধতির অনুপ্রেরণা [Zhao et al.](https://proceedings.mlr.press/v139/zhao21c.html)। এটি তাঁদের পদ্ধতির সরাসরি reproduction নয়।
- [MobileCLIP-S0](https://huggingface.co/apple/MobileCLIP-S0) এর [Xenova ONNX export](https://huggingface.co/Xenova/mobileclip_s0) দিয়ে আলাদা image–text matching baseline। UCF label-প্রতি ইংরেজি description আগে একবার encode করা। RGB resize, center crop ও rescale। নির্বাচিত frame-এর normalized embedding-এর গড় আবার normalize করে cosine similarity। কম top-2 margin-এ শেষ frame-এর feature পুনর্ব্যবহার করে বাকি তিনটি encode করা হয়। Cutoff validation-এ ০ থেকে ০.১, ধাপ ০.০০৫, সর্বোচ্চ ৫০% retry, tie হলে কম retry। Test-এ সত্যিকারের adaptive call এবং fixed run-এর উত্তর এক কি না assertion আছে। ONNX CPU দুই thread। Text setup বাদ। আলাদা runtime-এর এই ফল model size-এর causal effect দেখায় না। Frame order বদলালেও mean pooling একই থাকবে।
- [COCO128](https://docs.ultralytics.com/datasets/detect/coco128) train2017 থেকে diagnostic। Detector-এর সঙ্গে training overlap সম্ভব। YOLOX score > ০.৩৫, প্রতি class-এ NMS ০.৪৫। একই class এবং IoU ≥ ০.৫০-এ score-এর ক্রমে one-to-one match। Single-point precision/recall, mAP নয়। Missing label থাকলে empty ground truth। Diagnostic-কে নতুন পরিবেশে expected performance ধরা যাবে না।
- ভিডিও ফলের uncertainty interval একই source group-এর clip একসঙ্গে রেখে ২,০০০ bootstrap draw। অল্প source group-এ interval অস্থির। Clip accuracy ছাড়াও per-class results, coverage, ভুল confident answer, mean option mass, ECE, Brier, সময়ে সঠিক response এবং ভুল সংশোধন বনাম regression JSON-এ আছে। Timely statistic-এ inference clock ব্যবহৃত হয়েছে, মুখে বলা পূর্ণ উত্তরের সময় নয়।

## ফল পুনরায় তৈরি

নতুন setup-এ Python 3.12 x64, .venv ও requirements.txt প্রয়োজন। এই মেশিনে তিনটি মডেল ও test data local। পুনরায় setup-এর জন্যই fetch scripts। ওজন, লাইসেন্স ও distribution terms মূল provider-এর। Offline run-এর আগে fetch_video.py, fetch_clip.py, fetch_diagnostics.py একবার চালাও এবং YOLOX-এর জন্য README দেখো।

~~~powershell
& $py -m unittest -v
& $py decode_audit.py
& $py detector_audit.py
& $py video_benchmark.py 256
& $py video_benchmark.py 500
& $py mobile_benchmark.py
& $py verify_video.py
& $py probe_resolution.py 256
& $py probe_resolution.py 500
~~~

video_benchmark.py existing trace-এর শেষ সম্পূর্ণ row থেকে resume করে। একদম নতুন run-এর জন্য আগের results directory আলাদাভাবে সংরক্ষণ করো। অন্য script-এর summary পুনরায় তৈরি হয়। verify_video.py দুই trace-এর completeness, score এবং metadata যাচাই করে, report লেখে ও example run করে। প্রথমবার CPU benchmark দীর্ঘ সময় নিতে পারে।
## দ্রুত পরীক্ষা ও কোডের মানচিত্র

প্রথম পছন্দ **Test-Live.cmd**। Enter দিলে sample clip-এর চলতি ফল দেখাবে। নিজের ভিডিওর path অথবা C দিয়ে camera নির্বাচন করলে ২ বা তার বেশি সম্ভাব্য বর্ণনা ইংরেজিতে কমা দিয়ে আলাদা করে লিখতে হবে। যেমন an empty chair, a person sitting, a person standing। এটি prompt-এর সঙ্গে মিল খোঁজে। তালিকার সবকটি ভুল হলেও কোনো একটির সঙ্গে মিল বেশি হতে পারে। Top-two cosine gap ০.০২-এর নিচে "নিশ্চিত নই" দেখানো হয়। এই সীমা পরীক্ষামূলক। বিরক্তিকর ভুল এড়ানোর নিশ্চয়তা নেই। নিজের ভিডিও আর live camera-র accuracy যাচাই করা হয়নি।

~~~powershell
& $py try_fast_video.py
& $py rolling.py --video data/ucf/v_BandMarching_g21_c06.avi
& $py rolling.py --camera 0 --labels "a person sitting" "a person standing" "an empty room"
& $py rolling_benchmark.py
~~~

rolling.py প্রতি ২৫০ ms-এ একটি frame নেয়। আগের তিনটি embedding রাখে, তাই নতুন একটির হিসাব লাগে। পরপর দুই sampled thumbnail-এর mean absolute difference > ৫৫ বা সময়ের gap > ৭৫০ ms হলে history reset। Overlay বা speech নেই। ২৫০ ms-এর চেয়ে পুরোনো ফল suppress করা হয়। ৪ Hz update, ৩০ FPS classification নয়। ২০ ms-এ inference হলেও ঘটনা sample-এর ঠিক পর ঘটলে আরও প্রায় ২৫০ ms অপেক্ষা হতে পারে। Camera driver buffering মাপা হয়নি।

| ফাইল | ভূমিকা |
|---|---|
| video_qa.py, live_video.py | Frozen SmolVLM2 forced choice, live experiment with stale rejection |
| video_benchmark.py, video_report.py | ১০টি option-এ ২টি মডেলের ৮৪০টি scored forward pass ও replay |
| video_center.py, video_reliability.py | option bias ও abstention analysis |
| mobile_match.py, mobile_benchmark.py | text embedding cache, fixed ও adaptive matching |
| rolling.py, rolling_benchmark.py | একই clip-এর সাম্প্রতিক ৪ frame-এর চলমান মিল |
| detector_audit.py, decode_audit.py | label matching ও time cutoff পরীক্ষা |
| test_video.py, test_fast.py, test_nirvor.py | unit ও integration tests |

rolling benchmark-এ একই ৭৫টির প্রতিটি আলাদাভাবে শুরু করা হয়। প্রতি clip-এর শেষ scheduled update-এর raw top-1 label একবার score হয়। Intermediate update-এ একই ground truth প্রয়োগ করে কৃত্রিমভাবে sample count বাড়ানো হয়নি। এটি offline replay। টার্মিনালে দেখানোর সময় uncertainty filter আলাদা। raw classification-এর সঙ্গে সেই filtered output-এর coverage গুলিয়ে ফেলো না।

## অতিরিক্ত রান

~~~powershell
& $py rolling_audit.py
& $py stress_unknown.py
& $py native_video.py
~~~

native_video.py-এর জন্য video500-256.jsonl আগে লাগবে। একই ৪ frame ও ১০টি option রেখে ৫১২ px-এ ৫০০M পরীক্ষা করে। Test-Video.cmd এখন default 500M, edge 512, দুই order। সময় কয়েক সেকেন্ডের বেশি লাগতে পারে। পুরোনো results/manual-example.txt হলো 256M/256 px-এর ডায়াগনস্টিক। results/manual-native.txt-এ updated launcher-এর ফল। verify_video.py চালালে নতুন default-এ manual-example.txt পুনরায় তৈরি হয়। ৫০০M-এর ৫১২ px run-এ accuracy বেড়েছে, তবে এটি শুধু সীমিত task-এর ফল। এই ডেমোর নিজস্ব হ্যাঁ/না প্রশ্নে ৮৮% দাবির ভিত্তি নেই।

