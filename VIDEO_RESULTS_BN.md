# NirvorAI | Video experiment 01

১৫ ডিসেম্বর ২০২৬ · Windows CPU · [পরীক্ষার ধাপ ও সীমা](VIDEO_TEST_BN.md)

**সিদ্ধান্ত** — পরিচিত কয়েকটি কাজের মধ্যে মিল খুঁজতে MobileCLIP-S0 ব্যবহার করে দেখা যায়। মুক্ত প্রশ্ন, দূরত্ব, ঘটনার ক্রম, বাংলা কণ্ঠ বা বাস্তব চলাচলের জন্য কোনো model এখনও নির্বাচনযোগ্য প্রমাণিত হয়নি। Video embedding reuse-এর পরবর্তী গবেষণায় frame change ও প্রশ্নের ধরন অনুযায়ী history বাছাই পরীক্ষা করা দরকার।

## ৭৫টি আলাদা test clip-এ একই ১০টি কাজের মধ্যে নির্বাচন

১০ class, ৩০ source group। Val ৩০ clip, group overlap শূন্য। সময়ের একক ms। ফল decoded sampled input থেকে score পর্যন্ত। Setup ও speech বাদ। MobileCLIP-এর ক্ষেত্রে প্রথমেই দশটি বর্ণনার vector তৈরি হয়। SmolVLM2-তে প্রতি প্রশ্নে prompt processing অন্তর্ভুক্ত। Absolute latency একই PC-তে দুই ভিন্ন বাস্তবায়নের।  

| পদ্ধতি | সঠিক | Accuracy | p50 | p95 |
|---|---:|---:|---:|---:|
| [SmolVLM2-256M](results/video256-256.json), ১ frame | 4/75 | 5.3% | 532 | 706 |
| একই, ২ frame | 4/75 | 5.3% | 874 | 1169 |
| একই, ৪ frame | 4/75 | 5.3% | 1471 | 1927 |
| [SmolVLM2-500M](results/video500-256.json), ১ frame | 12/75 | 16.0% | 1015 | 1472 |
| একই, ২ frame | 12/75 | 16.0% | 1508 | 1896 |
| একই, ৪ frame | 19/75 | 25.3% | 2373 | 3273 |
| একই, adaptive replay | 18/75 | 24.0% | 1083 | 3559 |
| [MobileCLIP-S0](results/mobileclip.json), ১ frame | 64/75 | 85.3% | 32.4 | 37.3 |
| একই, ২ frame | 66/75 | 88.0% | 66.4 | 70.9 |
| একই, ৪ frame | 68/75 | 90.7% | 131.1 | 141.5 |

### ফলের অর্থ

- সবচেয়ে বেশি দেখা class সব সময় বললে ১১/৭৫ বা ১৪.৭%। ২৫৬M-এর স্থির option order-এ সব উত্তর ছিল balance beam gymnastics। ৫০০M-এ চার frame-এ ১০টি ভুল সংশোধন ও ৩টি সঠিক উত্তর নষ্ট হয়েছে। Paired accuracy পরিবর্তনের group bootstrap 95% interval −১.৪ থেকে +২১.৬ percentage point। নির্ভরযোগ্য উন্নতি দাবি করার জন্য অপর্যাপ্ত।
- চার frame রেখে উত্তর তালিকা উল্টালে ২৫৬M-এর ০/৭৫ ও ৫০০M-এর ১/৭৫ উত্তর আগের label-এ স্থির। দুইবার একমত ও score ≥ ০.৮ ও mass ≥ ০.৫ নিলে দুই model-এই ০/৭৫ উত্তর দেওয়া যায়। এক্ষেত্রে selective accuracy অনির্ধারিত। [২৫৬M reliability](results/video256-256.reliability.json) এবং [৫০০M reliability](results/video500-256.reliability.json)।
- Validation option prior বাদ দিয়ে দুই order একত্র করলে [২৫৬M](results/video256-256.centered.json) ৯/৭৫, [৫০০M](results/video500-256.centered.json) ২৯/৭৫। দ্বিগুণ inference খরচ। এটি exploratory।
- ৫০০M adaptive replay প্রথম উত্তরের conditional score ০.২৯-এর নিচে হলে চার frame-এ আবার দেখে। ১৬টি retry-তে accuracy ১৮/৭৫। সর্বদা চার frame-এর চেয়ে median কম, কিন্তু p95 বেশি। ২৫৬M ও MobileCLIP-এ validation objective retry না করাই বেছে নিয়েছে। তাই এই পরীক্ষায় confidence routing-এর বাড়তি লাভ প্রতিষ্ঠিত হয়নি।
- MobileCLIP চার frame-এর macro recall ৮৯.১%। ৩০ group ধরে bootstrap accuracy interval ৭৮.২–১০০%। ৭টি ভুলের মধ্যে ছয়টি basketball dunk। ১ frame-এ ৭৫টির মধ্যে ৫১টি ৩৩.৩৩ ms-এর মধ্যে। তাই ৩০ FPS guarantee নেই। কোনো model-এর ১০-option ফলকে সাধারণ assistive accuracy বলা যাবে না।
- [Detector audit](detector-audit.json) এ COCO128-এর ৯২৯ annotation-এ TP ৩৫৫, FP ১২৩ ও FN ৫৭৪। Precision ৭৪.৩%, recall ৩৮.২%, F1 ৫০.৫%। কোনো বস্তু না পাওয়াকে সেই বস্তু নেই বলা যাবে না।
- [Decode audit](decode-audit.json) এ ৪০৫ clip-এর ৫৮,৭৫৪ decoded frame। ১১টি metadata mismatch। ভিন্ন sampling ও cutoff-এর ৪,৪৫৫টি frame comparison মিলেছে। [Stream trace](results/stream-example.txt) এ ৩৩৬ frame, foreground p95 ৩১ ms, ৭টির ৭টি VLM উত্তর এক সেকেন্ড অতিক্রম করে বাদ। এটি এক clip-এর replay।

## পুনরায় পরীক্ষা ও সীমাবদ্ধতা

- [Automatic tests](results/tests.txt) · [SmolVLM2 example](results/manual-example.txt) · [cutoff example](results/prefix-example.txt) · [MobileCLIP raw outputs](results/mobileclip-trace.json)
- [256M trace](results/video256-256.jsonl) · [500M trace](results/video500-256.jsonl)
- ডেটা ইংরেজি activity labels। নিজস্ব camera, speech recognition, speech synthesis, distance sensor, assistive domain video ও বাস্তব ব্যবহারকারী দিয়ে পরীক্ষা বাকি। এই গবেষণা demo-কে চলাচলের নির্দেশক হিসেবে ব্যবহার কোরো না।

## চলমান frame history

[Rolling test](results/rolling.json)-এ ৭৫টি clip থেকে ১,৬৬৮টি causal update। প্রতি clip-এর শেষ raw prediction সঠিক ৬৭/৭৫ বা ৮৯.৩%। ৯৫% group bootstrap interval ৭৬.৯–৯৮.৭%। Update p50 ৩৩.৫, p95 ৪০.৫ ms। প্রতিবার নতুন frame-টি encode করে সর্বোচ্চ ৩টি আগের vector রাখায় চার frame একবারে পুনরায় encode করার প্রয়োজন পড়ে না। আগের ৪-frame test পুরো clip জুড়ে সমানভাবে sample নেয়, এখানে সাম্প্রতিক প্রায় ০.৭৫ সেকেন্ড। তুলনায় evidence ও temporal window আলাদা। ৪ update/s-এ sampling gap ২৫০ ms। প্রতি update-এর সময়কে camera-to-user latency বলা যাবে না।

[Margin filter audit](results/rolling-filter.json)-এ শেষ update-এ margin ০.০২-এর নিচে হলে উত্তর না দিয়ে ২১টি clip বাদ পড়ে। ৫৪/৭৫টিতে উত্তর এসেছে, coverage ৭২%। ওই ৫৪টির সব label মিলেছে। প্রকৃত ব্যবহারে শূন্য ভুলের দাবি করা যাবে না। একই ১০ label থেকে বেছে নেওয়া বাধ্যতামূলক ছিল। পুরো ভিডিওর মধ্যবর্তী update-এর timestamp-ভিত্তিক ground truth নেই। [উদাহরণ](results/live-example.txt)।

## ৫১২ পিক্সেল ও তালিকার বাইরের পরীক্ষা

চারটি ফ্রেমে ৬৪ visual token থেকে ২৫৬ token-এ বাড়ালে মডেলভেদে বড় পার্থক্য দেখা যায়। একই ১০ validation clip-এ ২৫৬M ১ থেকে ২ এবং ৫০০M ৪ থেকে ৮ সঠিক। [256M probe](results/resolution-256.json) ও [500M probe](results/resolution-500.json)। ২৫৬M-এর ৫১২-pixel সেটিং পুরো test-এ চালানো হয়নি।

[SmolVLM2-500M, 512 px](results/native500.json) একই ৭৫টি test clip ও একই frame index-এ ৬৬/৭৫ সঠিক (৮৮.০%, group bootstrap ৯৫% interval ৭৫.৪–৯৭.৫%)। ২৫৬ px-এর তুলনায় ৪৭টি ভুল সংশোধন ও শূন্য regression। p50 ৬,৯১৮ ms, p95 ৭,৭২৯ ms। ৫০০ ms-এ সঠিক উত্তর ০। ৫১২ px-এর full test-এ মূল option order ব্যবহৃত হয়েছে, বিপরীত ক্রমে স্থায়িত্ব এখনও যাচাই হয়নি। এই ফল exploratory। ২৫৬ px ব্যর্থতার পর model ও resolution বাছা হয়েছে। ৬৮ বনাম ৬৬ দিয়ে MobileCLIP-এর সাধারণ শ্রেষ্ঠত্ব প্রমাণ করা যায় না।

[Unknown input stress test](results/unknown.json)-এ ১০টি action prompt-এর margin rule ১৬টি solid, ২৪টি noise, ২৪টি gradient-এর কোনোটিতে উত্তর দেয়নি। COCO128-এর অন্তত একটি label আছে কিন্তু person annotation নেই এমন ৬৫টির মধ্যে ১৭টি margin পার হয়েছে। এটি বন্ধ তালিকার সীমাবদ্ধতার ইঙ্গিত। Person annotation না থাকা নিশ্চিত negative ground truth নয়। নতুন scene ও prompt-এ একই ফল প্রত্যাশা করা ঠিক হবে না।

[দ্রুত launcher](results/launcher.txt) · [৫১২ px launcher](results/manual-native.txt) · [পূর্ণ resolution raw trace](results/native500.jsonl)
