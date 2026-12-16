# NirvorAI | Literature review ও গবেষণা পরিকল্পনা

**প্রথমে পড়ো** — [Multimodal ও live video বিশ্লেষণ](STREAMING_REVIEW_BN.md)। নিচের detector এবং single-image VQA ফল আলাদা pilot। Live model ও latency target এখনও পরীক্ষাধীন।

১৫ ডিসেম্বর ২০২৬ · প্রস্তাবনার §৪–৯ ও Figure 2–3 অনুসারে · গবেষণা সিদ্ধান্তের প্রথম সংস্করণ

**Detector-only baseline** — YOLOX-Nano দিয়ে আলাদা frame পরীক্ষা করা হয়েছে। মডেল লোডের পর decoded frame থেকে বাংলা object label পর্যন্ত p95 ≤ 33 ms প্রাথমিক লক্ষ্য। ক্যামেরা থেকে ব্যবহারকারীর কাছে feedback পৌঁছানোর সময় আলাদা মাপো। Multimodal পরীক্ষায় প্রশ্ন ও সময় অনুযায়ী visual evidence বাছাই করতে হবে। লাইভ পথে কোনো blocking VLM retry থাকবে না। একই object-presence প্রশ্নে detector-only, VLM-only ও budgeted cascade-এর accuracy, abstention এবং latency আলাদা করে report করো। Detector score-কে VLM confidence হিসেবে ব্যবহার কোরো না। [পরীক্ষা ও সীমা](README.md)

**VLM গবেষণার সিদ্ধান্ত** — SmolVLM-256M দিয়ে object presence যাচাই করো। একই ছবিতে একটি সস্তা এবং একটি বেশি খরচের prediction সংগ্রহ করো। 500M দিয়ে ফলটি পুনরায় পরীক্ষা করো। বড় GPU পাওয়া গেলে Qwen3-VL-2B দিয়ে দেখো পদ্ধতিটি অন্য architecture-এ কাজ করে কি না। সবচেয়ে ভালো মডেল চূড়ান্ত হবে একই প্রশ্নে একই মেশিনে সময়, ভুল ও মেমরি মাপার পরে।

**প্রস্তাবিত শিরোনাম** — When Does a Second Look Help? Calibrated, Budget-Constrained Visual Refinement for Offline Assistive Question Answering.

## ১। গবেষণার প্রশ্ন

- RQ1. প্রথম উত্তরের confidence থেকে ভুল অনুমান করা যায় কতটা? ছোট বস্তু, ঝাপসা ছবি ও নতুন পরিবেশে calibration কতটা বদলায়?
- RQ2. একই সংখ্যক দ্বিতীয় প্রচেষ্টা দিলে কোন নিয়ম বেশি ভুল ঠিক করে? কম confidence, প্রত্যাশিত নিট লাভ, নাকি random নির্বাচন? একই সময় খরচেও কি ফল টেকে?
- RQ3. বাংলা কণ্ঠে প্রশ্ন থেকে উত্তর পর্যন্ত কোন ধাপে বেশি সময় ও ভুল হয়? অনিশ্চিত হলে ছবি আবার তুলতে বলা কতটা কার্যকর?

লক্ষ্য হলো frozen model-এর বাইরে সিদ্ধান্তের নিয়ম যাচাই করা। প্রথম পর্যায়ে supervised post-hoc calibration আছে। Backbone-এর weight পরিবর্তন নেই। একে সম্পূর্ণ training-free বললে calibration data ব্যবহারের তথ্য হারাবে।

## ২। Literature review ও প্রস্তাবনার সংশোধন

এটি লক্ষ্যভিত্তিক narrative review। arXiv, CVF, ACL Anthology, PMLR, মূল dataset ও model card-এ visual pruning, resolution selection, selective VQA, second look, confidence calibration, Bangla ASR এবং offline deployment খোঁজা হয়েছে। কাছাকাছি কাজকে অগ্রাধিকার দেওয়া হয়েছে। এটি exhaustive systematic review নয়। arXiv লিংকগুলোকে এখানে preprint হিসেবে ব্যবহার করা হয়েছে।

| গবেষণা | কী শিখলাম | NirvorAI-তে তার প্রয়োগ ও সীমা |
|---|---|---|
| [Fit and Prune, Ye et al.](https://arxiv.org/abs/2409.10197) | নির্দিষ্ট budget-এ attention distribution-এর পরিবর্তন কমিয়ে pruning recipe বেছে নেয়। | নির্দিষ্ট খরচে দক্ষতার baseline। প্রথম উত্তর ভুল হওয়ার সম্ভাবনা একা জানায় না। PDF §৯-এ Fayyaz-এর বদলে **Weihao Ye et al.** হবে। |
| [AIM, Zhong et al., ICCV 2025](https://openaccess.thecvf.com/content/ICCV2025/papers/Zhong_AIM_Adaptive_Inference_of_Multi-Modal_LLMs_via_Token_Merging_and_ICCV_2025_paper.pdf) | merging ও progressive pruning দিয়ে redundancy কমায়। | একবারের forward pass সস্তা করা ও দ্বিতীয়বার দেখার সিদ্ধান্ত আলাদা করে ablate করতে হবে। |
| [ATP-LLaVA, Ye et al., CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/papers/Ye_ATP-LLaVA_Adaptive_Token_Pruning_for_Large_Vision_Language_Models_CVPR_2025_paper.pdf) | input ও layer অনুযায়ী token pruning বদলায়। | LLaVA পদ্ধতির জন্য আলাদা compatible setup দরকার। SmolVLM-এ resolution পরিবর্তনকে ATP-LLaVA reproduction বলা যাবে না। |
| [AdaptInfer, Zhang et al.](https://arxiv.org/abs/2508.06084) | text guidance দিয়ে visual token score ও pruning layer নির্ধারণ করে। | proposal §৪-এ এই কাজকে token optimization-এর অধীনে রাখো। এটি assistive user study নয়। শিরোনামে “via Dynamical Text Guidance”। |
| [CARES, ACL 2026](https://aclanthology.org/2026.acl-long.102/) | image ও query দেখে আগেই উপযুক্ত resolution অনুমান করে। | সবচেয়ে প্রাসঙ্গিক pre-inference comparator। এর selector খরচ আর আমাদের low pass দুটোই গুনতে হবে। |
| [C²-Routing, 2026](https://arxiv.org/abs/2611.14469) | ছোট detail-এর জন্য crop ও বিস্তৃত তথ্যের জন্য global compression-এর মধ্যে নির্বাচন করে। | ROI extension-এ context হারানোর ঝুঁকি আছে। প্রথম experiment-এ পুরো ছবিই রাখো। |
| [Look Again, Then Trust, Do et al., 2026](https://arxiv.org/abs/2612.05322) | low-res attention দিয়ে region বেছে KV cache-এ তথ্য যোগ করে। দ্বিতীয়বারেও উত্তর একই থাকা full-image agreement অনুমানে শক্তিশালী সংকেত। | সবচেয়ে সরাসরি overlap। Full-image agreement ও ground-truth correctness আলাদা। Stability জানতে দ্বিতীয় pass লাগে, প্রথম pass-এর free feature হিসেবে ব্যবহার করলে cost leakage হবে। |
| [Guo et al., ICML 2017](https://proceedings.mlr.press/v70/guo17a.html) | held-out data-তে temperature scaling দিয়ে classification confidence সংশোধন। | binary logits-এ শুরু করা যায়। পুরো caption-এর সত্যতা এতে প্রতিষ্ঠিত হয় না। |
| [Whitehead et al.](https://arxiv.org/abs/2204.13631) ও [Dancette et al., CVPR 2023](https://openaccess.thecvf.com/content/CVPR2023/papers/Dancette_Improving_Selective_Visual_Question_Answering_by_Learning_From_Your_Peers_CVPR_2023_paper.pdf) | selective VQA-তে কখন উত্তর এড়াতে হবে ও selector শেখার প্রশ্ন। | শুধু উত্তর দেওয়া প্রশ্নের accuracy দেখালে coverage গোপন থাকে। দুটোই দেখাতে হবে। |
| [FrugalGPT](https://arxiv.org/abs/2305.05176) ও [Glance, 2026](https://arxiv.org/abs/2612.21516) | cascade, escalation এবং বাড়তি তথ্যের প্রত্যাশিত লাভ নিয়ে কাজ। | লাভভিত্তিক routing-এর পূর্বসূরি আছে। আমাদের পরীক্ষায় একই VLM-এর resolution বদলায় এবং CPU সময় সরাসরি মাপা হয়। |
| [Beyond Visual Perception](https://arxiv.org/abs/2502.16098) ও [ORBIT, ICCV 2021](https://openaccess.thecvf.com/content/ICCV2021/papers/Massiceti_ORBIT_A_Real-World_Few-Shot_Dataset_for_Teachable_Object_Recognition_ICCV_2021_paper.pdf) | ব্যবহারকারীর অভিজ্ঞতা ও ব্যক্তিগত জিনিস চেনার বাস্তব পরিস্থিতি তুলে ধরে। | স্থানীয় ব্যবহারকারীর প্রশ্ন, ভুলের পর করণীয় এবং ক্যামেরা ঠিক করতে পারা আলাদা করে মূল্যায়ন করো। |

**Novelty claim-এর সীমা।** কেবল confidence কমলে zoom করা বা token কমানোকে নতুন বলা যাবে না। পরীক্ষাযোগ্য অবদান হতে পারে ছোট frozen VLM-এ ভুল সংশোধন ও সঠিক উত্তর নষ্ট হওয়ার পার্থক্য থেকে শেখা routing rule, সেটির বাস্তব CPU সময়ের তুলনা এবং Bangla assistive domain-এ calibration transfer। একই পদ্ধতির আরও prior art আছে কি না submission-এর আগে পুনরায় খুঁজতে হবে। প্রত্যাশিত ফল না এলেও কোন ক্ষেত্রে দ্বিতীয় pass ক্ষতি করে তার paired analysis মূল্যবান।

## ৩। Model shortlist

| Model | আনুমানিক FP16 weight মাত্র | পরীক্ষার সিদ্ধান্ত |
|---|---:|---|
| [SmolVLM-256M](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) | 0.51 GB | এই মেশিনের CPU pilot। 512×512 patch-এ 64 image token। Binary logits পাওয়া যায়। ছোট বস্তু ও hallucination আগে পরীক্ষা করো। |
| [SmolVLM-500M](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct) | 1 GB | [একই পরিবারের](https://arxiv.org/abs/2504.05299) দ্বিতীয় প্রার্থী। Processor, token count ও calibration আবার যাচাই করো। |
| [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) | প্রায় 4 GB | [অন্য architecture](https://arxiv.org/abs/2511.21631) দিয়ে generalization test। নতুন adapter ও pixel budget দরকার। |
| [Qwen2.5-VL-3B](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct) | প্রায় 6 GB | pixel budget নিয়ন্ত্রণ এবং Do et al.-এর সাথে তুলনার জন্য ঐচ্ছিক reference। |

এগুলো nominal parameter সংখ্যা × ২ byte। Runtime RAM-এ activations, image tiles, framework, cache ও ASR/TTS যোগ হবে। এখানে PyTorch FP32। 4-bit deployment করলে একই calibration বহাল ধরে নিও না। প্রথমে এক মেশিনে ৫০টি আলাদা ছবির dev pilot চালাও। memory limit ছাড়ালে বাদ দাও। কাছাকাছি accuracy হলে কম p95 latency ও কম peak RAM-কে অগ্রাধিকার দাও। Target board কেনার আগে sustained runtime, thermal throttling, battery ও মোট খরচ মাপো।

## ৪। বাস্তবায়িত অ্যালগরিদম

১. একই prompt-এ longest edge 512 (L), 1024 (H) এবং অপরিবর্তিত processor default (D) চালাও। D-তেও একই binary scoring। এটি standard free generation-এর বিকল্প পরীক্ষা নয়। বাস্তব adaptive ব্যবহারে আগে শুধু L, দরকারে একবার H।

২. Yes ও No-এর এক-token বানানভেদগুলোর logsumexp-এর পার্থক্য z। p = sigmoid(z/T)। c = max(p,1−p)। পুরো vocabulary-তে দুই শ্রেণির মোট probability mass m-ও রাখো। দুই option-ই দুর্বল হলে conditional c বেশি হতে পারে। T বেছে নাও calibration split-এ NLL কমিয়ে। একই T-এর monotonic transform ranking বদলায় না। তাই raw ও calibrated threshold sweep একই ফল দিতেও পারে।

৩. **Confidence baseline** — c < τ হলে H। **Gain rule** — c-এর পাঁচটি bin এবং m < 0.5 অনুযায়ী bucket। Calibration-এ প্রতি bucket-এ g = (ভুল থেকে ঠিক − ঠিক থেকে ভুল)/(n+10)। +10 একটি প্রাথমিক shrinkage choice। খালি bucket-এ gain শূন্য। Positive gain cutoff আর confidence threshold dev-এ আলাদাভাবে বেছে নাও। দ্বিতীয়বার দেখলে H-এর সিদ্ধান্ত ব্যবহার করো। কোনো test label দিয়ে সিদ্ধান্ত নয়।

৪. কোডে budget হলো dev-এ সর্বোচ্চ retry fraction। test-এ হার বদলাতে পারে। এটি hard latency cap নয়। সময়ভিত্তিক পরের experiment-এ gain/expected H milliseconds দিয়ে সাজাও। ডিভাইসে সময় অবশিষ্ট না থাকলে retry বাদ দিয়ে অনিশ্চয়তা জানাও।

৫. মোট adaptive সময় = L + gate + retry হলে H। যদি প্রতি প্রশ্নে L=2s ও H=8s হয়, 25% retry-তে gate বাদে গড় 4s। H-only থেকে দ্রুত হওয়ার শর্ত r < 1−L/H, এখানে 75%। উদাহরণটি মাপা ফল নয়। H-only-এর তুলনায় peak memory কমবেই এমন নিশ্চয়তা নেই।

## ৫। Dataset, evaluation ও সিদ্ধান্তের নিয়ম

- [POPE](https://arxiv.org/abs/2305.10355) দিয়ে binary pilot। [মূল format](https://github.com/RUCAIBox/POPE) থেকে random, popular, adversarial আলাদা রাখো। একই image তিন variant-এ থাকলে একই split রাখো। প্রথমে random-এর cal/dev-তে fit করে অন্যান্য variant-এর **একই held-out image IDs**-এ frozen rule প্রয়োগ করো। প্রতিটিতে আবার fit করা আলাদা in-domain পরীক্ষা। অভ্যন্তরীণ split-এর ফল official leaderboard score নয়।
- [VizWiz-VQA](https://vizwiz.org/tasks-and-datasets/vqa/) দিয়ে blind users-এর বাস্তব প্রশ্নে transfer। শুধু স্পষ্ট yes/no consensus থাকলে binary subset, selection rate প্রকাশ করো। “unanswerable” কখনো “no” নয়। Full VQA-এর জন্য generation, official soft scoring ও আলাদা answerability evaluation লাগবে।
- স্থানীয় pilot-এর প্রস্তাবিত শুরু ১০০টি আলাদা দৃশ্য, প্রতি দৃশ্যে positive ও plausible negative প্রশ্ন। indoor/outdoor, আলো, blur, আংশিক ঢাকা, ছোট বস্তু annotate করো। দুজন independent annotator ও disagreement adjudication রাখো। একই ব্যক্তি, স্থান বা burst একই partition-এ। অংশগ্রহণকারীর আগে প্রাতিষ্ঠানিক ethics process ও informed consent সম্পন্ন করো। কাঁচা ছবি/অডিও ন্যূনতম রাখো, restricted folder ও deletion date নির্ধারণ করো।
- প্রথমে cal/dev-এ চারটি outcome গুনো। দুটোই ঠিক, দুটোই ভুল, শুধু H ঠিক, শুধু L ঠিক। শুধু H ঠিক খুব বিরল হলে সম্ভাব্য gain-এর upper bound-ও ছোট। তখন বেশি resolution-এর বদলে অন্য model বা recapture পরীক্ষা করো।
- Freeze prompt, model revision, preprocessing, T, threshold, seed ও split। প্রস্তাবিত retry sweep 0/10/25/50/100%। একই test set-এ L, H, D, random, confidence, gain। সমান retry count মানেই সমান সময় নয়। Mean ms বনাম accuracy curve থেকে একই সময় ও একই accuracy-তে তুলনা করো। Random-এর ১০০টি shuffle রাখা হয়েছে। একই ছবি বারবার এলে paired bootstrap image ধরে ২,০০০ বার করে 95% interval দাও।
- কোডে আছে accuracy, ECE (10 equal-width bins), binary Brier, mean/p95 ms, token count, fixes ও regressions। আরও লাগবে precision/recall/F1, false positive rate, reliability plot, coverage বনাম selective error, risk at fixed coverage, p50, cold start, আলাদা process-এ প্রতি policy peak RAM। Energy meter থাকলে joules/query। FLOPs profiler যা মাপে তার operator coverage জানাও। Token count-কে FLOPs বলো না।
- Gate বাছাইয়ের প্রস্তাবিত শর্ত dev-এ H-only-এর চেয়ে সর্বোচ্চ ২ percentage point accuracy ক্ষতি এবং অন্তত ২০% mean latency সাশ্রয়। এগুলো provisional research targets। test দেখার আগে margin, sample size ও confidence interval rule স্থির করো। Test-এ CI প্রশস্ত হলে inconclusive লিখবে। ছোট pilot দিয়ে equivalence প্রমাণ হয় না।
- Ablation-এ confidence only, mass only, দুটো একসাথে, +10 বনাম অন্য shrinkage, H বনাম ROI, FP32 বনাম quantized এবং in-domain বনাম cross-domain comparison। Threshold বা crop test ফল দেখে পাল্টাবে না।

## ৬। Offline assistive system-এর পরবর্তী ধাপ

Push-to-talk → local Bangla ASR → সীমিত intent ও object dictionary → camera frame → adaptive VQA → বাংলা template → local speech। যেমন “সামনে কি চেয়ার আছে?” থেকে “Is there a chair in the image?”। প্রশ্ন বোঝা না গেলে আবার বলতে বলবে। বাংলা মুক্ত প্রশ্ন অনুবাদ ও পূর্ণ দৃশ্যবর্ণনা আলাদা milestone।

- [whisper.cpp](https://github.com/ggml-org/whisper.cpp)-এ multilingual base ও small তুলনা করো। [Bangladeshi Bangla ASR গবেষণা](https://arxiv.org/abs/2210.12921) অনুসারে domain shift পরীক্ষা করো। স্থানীয় speaker-disjoint quiet/noisy audio-তে WER, intent accuracy, real-time factor এবং endpoint delay রাখো।
- [MMS Bengali TTS](https://huggingface.co/facebook/mms-tts-ben) গবেষণার candidate, CC-BY-NC 4.0। অনুমোদিত recorded prompts-ও benchmark করো। শব্দ বোঝার হার ও first-audio latency মাপো।
- Distance sensor-এর timestamped reading আলাদা রাখো। একক range-কে camera-র নির্দিষ্ট বস্তুর দূরত্ব বলার আগে alignment ও association লাগবে। stale/invalid হলে দূরত্ব অজানা বলবে। Sensor feedback VLM-এর অপেক্ষায় আটকে রাখবে না। নিয়ন্ত্রিত bench test-এ reference distance, missed readings ও delay মাপো। এই prototype দিয়ে রাস্তা পার হওয়া বা চলাচলের নিরাপত্তা নির্ধারণ করা যাবে না।
- Airplane mode-এ cold boot থেকে camera, ASR, VLM, TTS test করো। কণ্ঠ, প্রশ্ন, ছবি সংরক্ষণ default off। manifest ও ID-তেও ব্যক্তিগত তথ্য দিও না। আলাদা করে capture-to-audio p95, ভুল প্রশ্ন বোঝা, ভুল দেখা এবং ভুল উচ্চারণ গুনো।

## ৭। Figure-পরবর্তী ১৮ মাসের পরিকল্পনা

| সময় | জমা দেওয়ার কাজ |
|---|---|
| মাস ১–২ | review matrix, গবেষণা প্রশ্ন, baseline protocol, ethics প্রস্তুতি |
| ৩–৪ | model shortlist, hardware limits, ৫০-image dev feasibility report |
| ৫–৬ | grouped dataset, L/H/D traces, calibration ও error analysis |
| ৭–৮ | threshold ও gain controller, budget sweep, freeze protocol |
| ৯–১০ | alternative action, second backbone, ablations |
| ১১–১২ | held-out comparison, bootstrap CI, failure cases |
| ১৩–১৪ | বাংলা speech, camera, distance bench integration |
| ১৫–১৬ | offline system tests, অনুমোদিত user evaluation, manuscript |
| ১৭–১৮ | thesis, reproducibility package, submission ও defence |

**এই সপ্তাহের deliverable** — smoke test পুনরায় চালানো, POPE manifest তৈরি, ৫০টি dev image-এর runtime estimate, corrections বনাম regressions table এবং 500M run-এর feasibility। README-তে command আছে।


