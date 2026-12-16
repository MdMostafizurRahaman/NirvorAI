# NirvorAI | Implementation plan v1

**সিদ্ধান্ত** — গবেষণার প্রথম পরীক্ষার model ও implementation sequence নির্ধারিত। Deployment model ও end-to-end timing এখনও খোলা। বিস্তারিত ভিত্তি [streaming review](STREAMING_REVIEW_BN.md) ও [literature review](RESEARCH_BN.md)।

## Model ও দায়িত্ব

| অংশ | প্রথম পছন্দ | তুলনা ও সীমা |
|---|---|---|
| Frozen multimodal backbone | [SmolVLM2-256M Video Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct) | [500M Video](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct) দ্বিতীয় candidate। দুই checkpoint-এর ফল এখন VIDEO_RESULTS_BN.md-তে আছে। বর্তমান smol256 আলাদা image checkpoint। |
| Continuous vision | YOLOX-Nano ONNX CPU, frame timestamp ও tracking | box ও region proposal। বাইরের class বা অস্পষ্ট দৃশ্য বাদ দেওয়ার gate নয়। |
| বাংলা input | whisper.cpp multilingual base, বাংলা language hint | small-এর সঙ্গে intent accuracy, WER, endpoint delay তুলনা। বাংলা transcript ও যাচাই করা English intent mapping দুটো পরীক্ষা। |
| বাংলা output | স্থানীয় recorded short phrases ও [MMS Bengali](https://huggingface.co/facebook/mms-tts-ben) দিয়ে variable text | MMS-এর CC-BY-NC 4.0 শর্ত বিবেচ্য। মাঝপথে অপ্রাসঙ্গিক বক্তব্য বাতিল করতে হবে। |
| Distance | timestamped range interface, প্রথমে recorded fixture | আসল sensor ও calibration বাকি। একই সময়ে কাছে বস্তু দেখা গেলেই তার সঙ্গে range যুক্ত করা যাবে না। |

## বাস্তবায়নের নির্ভরতা ও যাচাই

1. **Replay ও profiling** — local video, timestamped questions এবং optional range/audio দিয়ে reproducible run। ১/২/৪ frame-এ একই প্রশ্নে actual tokens, preprocess, first token, answer completion, peak RAM মাপো। Motion-এ এক frame শুধু control। ছোট dev run-এ current state, পরিবর্তন, past event, unanswerable ও scene change রাখো। Video evaluation-এর জন্য [EgoBlind](https://arxiv.org/abs/2503.08221) থেকে অনুমোদিত উদাহরণ এবং timestamp যাচাই করা clip নাও। ভবিষ্যৎ frame দিয়ে অতীতের উত্তর অনুমান নয়।
2. **Stream** — capture ও range আলাদা worker। RAM-এ bounded timestamped history, current frame-এর জন্য একটিমাত্র pending slot। ৩০ FPS input ও ৩ সেকেন্ডে ৪ sampled frames/second দিয়ে শুরু, memory ও motion miss মেপে পরিবর্তন। পূর্ণ ফ্রেমও নির্বাচনের সুযোগ রাখো। চলমান প্রশ্নের evidence snapshot আলাদা। Camera, detector, VLM, ASR একসঙ্গে চালিয়ে CPU contention মাপো।
3. **Controller** — বর্তমান দৃশ্যে সর্বশেষ frame, motion-এ অন্তত দুই সময়ের frame, অতীতে query-সংশ্লিষ্ট history। একই frozen model-এর প্রথম answer-এর reliability, scene change ও অবশিষ্ট সময় দেখে accept, ROI, extra frame বা abstain। Dev traces-এ retry কত ভুল শুধরায় ও কত ঠিক উত্তর নষ্ট করে মাপো। বেশি খরচ deadline ছাড়ালে retry নয়। Text-to-speech শুরুর আগে query ID ও validity আবার পরীক্ষা করো।
4. **Offline integration** — microphone → ASR → query with timestamp → visual inference + যাচাইযোগ্য range context → বাংলা response → audio। আলাদা event path-এ duplicate suppress করো। সংযোগহীন অবস্থায় cold start এবং দীর্ঘ run চালাও। Raw media সংরক্ষণ default off।
5. **Final selection** — participant/scene/video ধরে আলাদা calibration, dev, test। Dev-এ unmodified model, fixed frame count, matched-cost random, confidence-only ও proposed policy তুলনা। Test-এর আগে model, budget ও threshold freeze। প্রধান outcome সময়মতো সঠিক ও এখনও প্রাসঙ্গিক উত্তর / সব answerable প্রশ্ন। Coverage, wrong confident answers, missed events, false alerts, p95, peak RAM, energy যেখানে সম্ভব, সঙ্গে দাও।

## সময়ের পরীক্ষার নিয়ম

- প্রথম dev লক্ষ্য ৩০ FPS input-এ decoded frame থেকে label p95 ≤ ৩৩.৩ ms। এটি camera capture বা speech-এর ফল নয়।
- ঘটনাভিত্তিক feedback-এর জন্য event onset থেকে প্রথম প্রাসঙ্গিক সংকেতের সময় মাপো। ১০০/২৫০/৫০০ ms-এ ঠিক ও সময়মতো পাওয়া ফলের হার দাও।
- বাংলা প্রশ্নের জন্য কথা শেষ থেকে প্রথম অর্থবহ audio পর্যন্ত ৫০০/১০০০/২০০০ ms-এ success curve দাও। এই সীমাগুলো প্রস্তাবিত পরীক্ষার বিন্দু, ব্যবহারকারীর অনুমোদিত সর্বোচ্চ সময় নয়।
- মডেল বাছাইয়ে একই device ও latency budget-এ সময়মতো সঠিক উত্তরের হার বেশি হলে অগ্রাধিকার। কাছাকাছি হলে কম p95 ও RAM। দুই candidate-ই ব্যর্থ হলে quantized runtime ও hardware feasibility পুনর্মূল্যায়ন। Background worker দিয়ে অপেক্ষা কমানো যায় কি না আলাদা মাপো। দেরিতে আসা VLM result-কে real-time success ধরা যাবে না।

## কী বাকি

একই clip ও প্রশ্নে দুই checkpoint-এর প্রথম paired benchmark হয়েছে। [ফল](VIDEO_RESULTS_BN.md) ও [কমান্ড](VIDEO_TEST_BN.md) দেখো। সমকালীন sensor/audio, assistive video, target hardware ও ব্যবহারকারীর গ্রহণযোগ্য latency যাচাই বাকি।
