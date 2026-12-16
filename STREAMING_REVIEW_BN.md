# NirvorAI | মূল প্রস্তাবনা থেকে লাইভ multimodal গবেষণার নকশা

১৫ ডিসেম্বর ২০২৬ · সিদ্ধান্তের অবস্থা — গবেষণা নকশা। কোনো video model বা latency threshold চূড়ান্ত হয়নি।

## ১। কোন দাবির পক্ষে কী প্রমাণ দরকার

| প্রস্তাবনার স্থান (মুদ্রিত পৃষ্ঠা) | প্রয়োজন | প্রমাণের পরীক্ষা |
|---|---|---|
| §২–৩, পৃ. ৩–৪ | দৃষ্টিপ্রতিবন্ধী মানুষের জন্য real-time পরিবেশ বোঝা, ছোট ও আংশিক ঢাকা বস্তুর ক্ষেত্রে নির্ভরযোগ্যতা | গতিশীল দৃশ্যে কী ঘটেছে, কোথায় ঘটেছে এবং শুনতে পাওয়ার সময় বক্তব্যটি প্রাসঙ্গিক ছিল কি না |
| §৫–৬, পৃ. ৬–৭ | frozen lightweight multimodal model-এ উত্তর গ্রহণ বা বাড়তি তথ্য নেওয়ার সিদ্ধান্ত | একই checkpoint, input history, prompt ও hardware-এ fixed বনাম adaptive ফল |
| §৭, পৃ. ৮ ও Figure 2 | প্রথম prediction-এর reliability যাচাই, প্রয়োজন হলে targeted refinement | validation-এ confidence বনাম correctness, ভুল সংশোধন ও ঠিক উত্তর নষ্ট হওয়ার হার, অতিরিক্ত খরচ |
| §৭, পৃ. ৯ ও Figure 3 | camera, distance sensor, স্থানীয় বাংলা speech recognition ও synthesis, গোপনীয়তা | নেটওয়ার্ক বন্ধ রেখে কথা শেষ থেকে প্রথম অর্থবহ বাংলা অডিও, sensor delay, ব্যর্থতা ও memory মাপা |
| §৭, পৃ. ৯ | comparable quality ও compute-এ মূল্যায়ন | সমান সময়/শক্তিতে গুণমান, সমান গুণমানে সময়/শক্তি, paired uncertainty interval |

ব্যবহারকারীর পরবর্তী নির্দেশে milliseconds-এ recognition এবং ভবিষ্যতে video support যুক্ত হয়েছে। প্রস্তাবনায় নির্দিষ্ট FPS, সর্বোচ্চ ms বা বাধ্যতামূলক model নেই। এখন থেকেই timestamp সহ ধারাবাহিক input ধরে experiment সাজাতে হবে। ৩০ FPS-এ ফ্রেমের ব্যবধান ৩৩.৩ ms। এই সংখ্যাটি পুরো প্রশ্ন শুনে উত্তর দেওয়ার অনুমোদিত সময় নির্ধারণ করে না।

## ২। বর্তমান ফলের audit

- fast.py-এ YOLOX-Nano একটি ফ্রেম থেকে class ও box দেয়। target দিয়ে পরে label filter করা হয়। বাংলা নাম lookup। পূর্ববর্তী ফ্রেমের সাথে সম্পর্ক, spoken query, range বা VLM inference এখানে নেই। camera loop-এ টেক্সট প্রদর্শনের মধ্যে অন্তত ৫০০ ms বিরতি আছে। ৮.৮৮ ms সংখ্যাটি একই decoded ছবির analysis-এর mean।
- vision.py-তে সত্যিকারের image + question inference আছে। শুধু প্রথম token-এর yes/no score নেওয়া হয়েছে। ask.py বাংলা text template দেখায়। বাংলা speech recognition, spoken response বা open-ended description মাপা হয়নি।
- smoke-results.jsonl-এ চারটি low pass ১,৭৫৬–৩,৮৫৫ ms। ৩০ FPS ধরলে অপেক্ষায় প্রায় ৫৩–১১৬টি frame interval পেরোয়। dog প্রশ্নে retry-সহ ৯,৭২৭.৯৫ ms বা প্রায় ২৯২ interval। মডেল স্থির ছবির উত্তর শুধরালেও চলমান দৃশ্যে ততক্ষণে প্রশ্নের বিষয় বদলাতে পারে। এগুলো সময় থেকে হিসাব, live video measurement নয়।
- evaluate.py-তে dev retry fraction বেঁধে দেওয়া হয়। এটি individual deadline, concurrent load, frame age বা stale answer মাপে না। চার প্রশ্নে accuracy এবং নতুন scene-এ accuracy এক বিষয় নয়।
- তাই detector একা thesis baseline-এর বিকল্প নয়। বর্তমান FP32 VLM-কে প্রতিটি frame-এর পথে রাখারও প্রমাণ নেই। দুই মডেলের আলাদা সময় যোগ করে integration-এর latency দাবি করা যাবে না।

## ৩। কাছাকাছি গবেষণা এবং বাকি প্রশ্ন

| কাজ | আমাদের পরীক্ষায় প্রভাব |
|---|---|
| [EgoBlind](https://arxiv.org/abs/2503.08221) | ১,৩৯২টি first-person video ও ৫,৩১১টি প্রশ্ন। বাস্তব assistive intent বাছাইয়ের ভিত্তি। সব প্রশ্নের নির্ভরযোগ্য query time আছে ধরে নেওয়া যাবে না। |
| [VIABench](https://arxiv.org/abs/2607.14660) | নিজে থেকে ঘটনার কথা জানানো ও ব্যবহারকারীর প্রশ্নের উত্তর দেওয়া আলাদাভাবে পরীক্ষা করে। সব সময় কথা বলা user benefit প্রমাণ করে না। |
| [OVO-Bench](https://arxiv.org/abs/2501.05510) ও [StreamingBench](https://arxiv.org/abs/2411.03628) | বর্তমান, অতীত ও চলমান ঘটনা আলাদা রাখো। প্রশ্নের পরের frame দেখে আগের সময়ের উত্তর score করলে leakage হবে। |
| [TGLG](https://arxiv.org/abs/2505.11326) | বক্তব্যের সঠিকতার পাশাপাশি সময়ের সঙ্গতি জরুরি। বাংলা অডিওর প্রথম কার্যকর শব্দের timestamp নাও। |
| [StreamingVLM](https://arxiv.org/abs/2510.09608) | সীমিত cache দিয়ে দীর্ঘ stream পরিচালনার প্রাসঙ্গিক কাজ। এর training ও hardware ফল আমাদের CPU-তে সরাসরি প্রযোজ্য নয়। |
| [ReQuest](https://arxiv.org/abs/2607.01737) এবং [Look Again, Then Trust](https://arxiv.org/abs/2612.05322) | uncertainty দিয়ে বাড়তি frame বা region নেওয়ার prior art আছে। নতুনত্বের পরীক্ষায় সময়সীমা, scene change এবং ground-truth লাভ একসাথে দেখাতে হবে। |
| [PAVE](https://arxiv.org/abs/2611.32996) | সঠিক উত্তরেও দিক, প্রয়োজনীয় তথ্য ও সংক্ষিপ্ততা গুরুত্বপূর্ণ। বাংলা ব্যবহারকারীর পছন্দ স্থানীয়ভাবে যাচাই দরকার। |

**পরীক্ষাযোগ্য প্রশ্ন** — একই frozen model এবং একই সময়সীমায়, প্রথম উত্তরের calibrated reliability, দৃশ্য পরিবর্তন ও অবশিষ্ট সময় ব্যবহার করে বেছে নেওয়া অতিরিক্ত প্রমাণ কি fixed sampling অথবা confidence-only পদ্ধতির তুলনায় সময়মতো সঠিক ও কার্যকর উত্তর বাড়ায়? এটি সম্ভাব্য contribution। অনুরূপ সব কাজ বাদ গেছে এমন দাবি করা হচ্ছে না।

## ৪। Live scenario দিয়ে design যাচাই

| পরিস্থিতি | প্রয়োজনীয় প্রমাণ | ভুল হলে কীভাবে ধরা পড়বে |
|---|---|---|
| “সামনে কী আছে?” | সর্বশেষ দৃশ্য ও প্রাসঙ্গিক object/region | প্রশ্নের পর camera ঘুরিয়ে দিলে পুরোনো বিবরণ যেন বর্তমান হিসেবে না শোনায় |
| “লোকটা কোন দিকে গেল?” | সময়ক্রমসহ একাধিক frame, track continuity, camera motion | একই clip উল্টো ক্রমে চালিয়ে direction পরিবর্তন পরীক্ষা, এক frame-এ অনুমান করলে abstain |
| “এইমাত্র কী দেখেছিলাম?” | প্রশ্নের আগে সীমিত history | বর্তমানের বদলে সঠিক অতীতের interval বাছাই, history নেই হলে স্পষ্ট বলা |
| “চেয়ারটা কত দূরে?” | synchronized range, sensor field of view, camera alignment ও নির্ভরযোগ্য object association | একাধিক বস্তু বা পুরোনো reading থাকলে বস্তুর নামে range জুড়ে না দেওয়া |
| কোনো প্রশ্ন নেই | নতুন ও প্রাসঙ্গিক ঘটনার পরিবর্তন | missed event, false alert/minute, duplicate speech, interruption count |

## ৫। কোন মডেল কীভাবে বাছব

1. একই frozen video-capable model-এ শুরু করার প্রার্থী [SmolVLM2-256M Video](https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct) ও [500M Video](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct)। বর্তমান SmolVLM-256M-Instruct আলাদা checkpoint। Video input support থাকলেও streaming speed প্রমাণ করা লাগে। ১/২/৪ frame-এর actual visual tokens, preprocessing, first answer, RAM, accuracy মাপো। বাংলা প্রশ্ন সরাসরি বনাম যাচাই করা intent mapping আলাদা পরীক্ষা।
2. [MobileCLIP](https://arxiv.org/abs/2311.17049) দিয়ে image-text relevance যাচাইয়ের ঐচ্ছিক baseline। সীমিত prompt-এ relevance score দিতে পারে। স্বাধীনভাবে motion reasoning বা open-ended answer ধরে নেওয়া যাবে না। YOLOX কেবল ROI প্রস্তাব বা detector-only control। Selector-এর নিজস্ব latency ও ভুল যোগ করো।
3. একই VLM-এর CPU FP32 বনাম supported quantized runtime তুলনায় prompt, output normalization ও evidence একই রাখো। Quantization-এর পরে calibration আবার fit করো। [FastVLM](https://arxiv.org/abs/2412.13303) visual encoding latency-এর তুলনামূলক reference।
4. Offline বাংলা ASR, VLM ও TTS-কে আলাদা করে এবং একই সময়ে চাপ দিয়ে মাপো। আলাদা modules দিয়ে multimodal system করা যায়। কিন্তু প্রশ্নের অর্থ অনুযায়ী visual evidence সত্যিই বদলায় কি না, সেই ablation ছাড়া multimodal optimization দাবি দুর্বল।

## ৬। Controller ও সময়ের নিয়ম

- Capture, ASR endpoint, sensor reading, query, inference complete ও first meaningful audio একই monotonic clock-এ রাখো। Live data-র জন্য সীমিত RAM buffer। বর্তমানের কাজের backlog না জমিয়ে সর্বশেষ frame নাও। অতীতের প্রশ্নের জন্য timestamp অনুযায়ী history রাখো। ছবি ও কণ্ঠ default-এ disk-এ লিখো না।
- Motion প্রশ্নে এক frame দিয়ে শুরু করা অর্থহীন হতে পারে। ওই প্রশ্নে অন্তত দুই পৃথক সময়ের evidence দিয়ে শুরু করো। Current-state প্রশ্নে এক frame আর অতীতের প্রশ্নে relevant history দিয়ে শুরু করা যায়।
- Frozen model প্রথম উত্তর দেয়। Calibration features হিসেবে answer score, entropy, image quality, temporal consistency ও sensor age পরীক্ষা করো। একই স্থির ভুল দশ frame-এ ঘটলে দশটি independent vote ধরো না। ASR ভুল, VLM ভুল ও range ambiguity আলাদা reason code রাখো।
- Action set — গ্রহণ, selected ROI, অতীতের আরও keyframe, নতুন করে দেখা, অথবা অনিশ্চয়তা জানানো। Cal/dev-এ প্রতিটি action-এর correction, regression, added latency এবং stale হওয়ার ঝুঁকি মাপো। সবচেয়ে কম confidence আর সবচেয়ে বেশি লাভ এক জিনিস নয়।
- বাড়তি action-এর সম্ভাব্য p95 খরচ ও speech শুরু করার সময় অবশিষ্ট budget-এ না ধরলে action বাদ দাও। এটি soft forecast। আউটপুটের আগে আবার timestamp, query ID ও scene continuity পরীক্ষা করো। পুরোনো ফল ফেলে দাও। Historical query-তে scene বদলালেও আগের interval বৈধ থাকতে পারে।
- Range feedback আলাদা চলবে। একক sensor reading থেকে নির্দিষ্ট বস্তু চেনার দাবি নয়। No detection মানে পথ ফাঁকা নয়। গবেষণার prototype দিয়ে চলাচলের নিরাপত্তা নির্ধারণ করা যাবে না।

## ৭। পরীক্ষার ক্রম ও সিদ্ধান্ত

**প্রথমে feasibility।** Annotated video replay-তে একই প্রশ্নে latest frame, uniform 2/4 frames, fixed interval, random matched cost, confidence-only ও proposed controller চালাও। Online replay-তে নির্দিষ্ট timestamp-এর পরের frame লুকাও। Live clock-এ চলার সময়ে নতুন প্রমাণ নিলে তার অপেক্ষার সময় খরচে যোগ করো। ভবিষ্যতের frame দিয়ে পুরোনো query-এর score বদলাবে না। Original unmodified model baseline আলাদা রাখো।

**তারপর causal test।** ভিডিও উল্টানো, দৃশ্য বদলানো, বস্তু আড়াল, camera pan, noisy বাংলা query, stale sensor, delayed VLM result এবং মাঝপথে নতুন প্রশ্ন যোগ করো। একই video, ব্যক্তি বা স্থানের near-duplicate যেন calibration/development/test ভাগের মধ্যে না যায়। সীমিত media ব্যবহারের অনুমতি ও dataset terms যাচাই করো।

**ঘড়ি আলাদা রাখো।**

- Frame age = ব্যবহারের সময় − camera capture time। Decode শেষ থেকে মাপলে আলাদা নাম দাও।
- Proactive delay = ঘটনার শুরু থেকে প্রথম প্রাসঙ্গিক feedback। দেরিতে আসা alert, missed event ও false alert/minute আলাদা।
- Question latency = কথা শেষ থেকে প্রথম অর্থবহ বাংলা audio। শুধু “দেখছি” বললে timer থামবে না। সম্পূর্ণ উত্তর শেষ হওয়ার সময়ও রাখো।
- প্রধান outcome = সময়সীমার মধ্যে সঠিক ও তখনও প্রাসঙ্গিক উত্তর / সব answerable প্রশ্ন। পাশাপাশি selective risk, coverage, unanswerable handling, late fraction, stale response, p50/p95/p99, dropped frames, peak RAM ও energy/query। Abstain করে সব ভুল লুকানো যাবে না।
- Dev-এ বিভিন্ন millisecond deadline দিয়ে curve বানাও। ব্যবহারকারী ও device-এর প্রেক্ষিতে threshold test-এর আগে freeze করো। ফল video ধরে paired bootstrap করো। একই গুণমানে খরচ এবং একই খরচে গুণমান দুটোই দেখাও।

**Go/no-go।** কোনো model যদি সবচেয়ে ছোট বৈধ input-এও নির্ধারিত সময় মেটাতে না পারে, তার synchronous route বাতিল। model/runtime/hardware পরিবর্তন বা পৃথক asynchronous task বিবেচনা করো। Accurate কিন্তু দেরিতে আসা output-কে live success হিসেবে গুনবে না। সম্পূর্ণ pipeline-এর বাস্তব প্রমাণ ছাড়া কোনো real-time দাবি নয়।
