<div dir="rtl">

<p align="center"><b>العربية</b> · <a href="README.en.md">English</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-ar-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-ar-light.svg">
    <img src="assets/banner-ar-dark.svg" alt="وكلاء الذكاء الاصطناعي بالعربي: من الصفر إلى الاحتراف. طرفية تشغّل مساعد البحث: خطة، ثم استدعاء أدوات، ثم جواب مع مصدره" width="100%">
  </picture>
</p>

<h1 align="center">وكلاء الذكاء الاصطناعي بالعربي: من الصفر إلى الاحتراف</h1>

<p align="center"><img src="assets/mascot/welcome-wave.gif" alt="شخصية محسومة: مطوّر سعودي يلوّح بيده ويحمل حاسوبه" width="180"></p>

<p align="center"><b>تعلّم بناء وكلاء الذكاء الاصطناعي بالعربية، خطوة خطوة، بشيفرة تعمل واختبارات تمر دون مفتاح API.</b></p>

<p align="center">
  <img alt="Python 3.10+" src="assets/badges/python-ar.svg" height="34">
  <img alt="الاختبارات: دون اتصال وبلا مفتاح" src="assets/badges/tests-ar.svg" height="34">
  <img alt="الدروس: 13 من 13" src="assets/badges/lessons-ar.svg" height="34">
  <img alt="الشيفرة: MIT" src="assets/badges/code-ar.svg" height="34">
  <img alt="المحتوى: CC BY 4.0" src="assets/badges/content-ar.svg" height="34">
</p>

<p align="center">
  <a href="docs/00-setup/README.md"><img src="assets/buttons/start-ar.svg" alt="ابدأ الدرس 00" height="56"></a>
  <a href="#خريطة-الدورة"><img src="assets/buttons/map-ar.svg" alt="خريطة الدورة" height="56"></a>
</p>

<p align="center"><b>الدورة مكتملة: 13 درساً من الإعداد إلى <a href="docs/12-capstone/README.md">مشروع التخرّج</a>.</b></p>

<p align="center"><a href="docs/glossary.md">المسرد</a> · <a href="CONTRIBUTING.md">ساهم معنا</a></p>

## ما الذي يميّز هذه الدورة؟

دورات الوكلاء كثيرة، وأغلبها بالإنجليزية وعلى نصوص إنجليزية. هذه الدورة كُتبت بالعربية أولاً، وعلى مشكلات العربية نفسها:

<p align="center"><img src="assets/features-ar.svg" width="100%" alt="ما الذي يميّز هذه الدورة. مستندات عربية حقيقية: بحث يفهم العربية: يوحّد صور الألف والتاء المربوطة، ويحذف التشكيل، ويقرأ الأرقام الهندية. أمثلة من بيئتنا: النخلة ومراحل التمر، والتقويم الهجري ورمضان، والوقت في الرياض، وحاسبة تقبل الأرقام الهندية (٠١٢٣). انضباط في الكلفة: حدّ للكلفة يُفحص قبل كل طلب، وكلفة كل سؤال تُطبع أمامك، وجدول أسعار واحد مؤرَّخ. استشهادات تُفحص لا تُصدَّق: كل مصدر في الجواب يُصنَّف: صحيح، أو غير موجود، أو لم يقرأه الوكيل أصلاً. من الصفر، بلا إطار عمل: حلقة الأدوات تكتبها بيدك، وأدوات آمنة بلا eval، وحذف لا يتم إلا بموافقتك. اختبارات بلا مفتاح: كل مثال له اختبار يعمل دون اتصال بعميل وهمي، فتتعلّم دون أن تدفع شيئاً."></p>

## ماذا ستبني؟

<p align="center"><img src="assets/build-ar.svg" width="100%" alt="ماذا ستبني: برج من القطع. في القاعدة حلقة الوكيل (الدرس 01) والأدوات الآمنة وحلقة الأدوات (الدرس 02)، وفوقها التخطيط والذاكرة والتوقف الآمن، ثم حساب الكلفة وفحص الاستشهادات (الدرس 03)، وفي القمة مساعد البحث."></p>

في الدرس 03 تشغّل «مساعد بحث» يقرأ مستندات عربية محلية، ويضع خطة، ويستدعي أدوات البحث والقراءة، ثم يجيب ويذكر مصدر كل معلومة:

</div>
<div dir="ltr">

```console
$ python lessons/03/research_agent.py
Research assistant. Documents:
calligraphy.txt (9 lines): الخط العربي: فنّ الحرف
hijri.txt (8 lines): التقويم الهجري
palm.txt (9 lines): النخلة: شجرة الصحراء الكريمة
solar.txt (8 lines): الطاقة الشمسية: أساسيات
Ask in Arabic. Empty line to quit.

> ما مراحل ثمرة النخلة؟
plan: ابحث عن مراحل الثمرة / اقرأ الأسطر / أجب مع المصادر
تمرّ ثمرة النخلة بمراحل متتابعة، أشهرها في الخليج: الخلال ثم الرطب ثم التمر [palm.txt:5].
[stop: done | steps: 4 | citations: valid 1 | this question: $0.0xxx]
[session: 4 calls | in ... | out ... | cache w/r 0/0 | $0.0xxx]
```

</div>
<div dir="rtl">

<sub>شكل المخرجات للتوضيح فقط، وليس نتيجة تشغيل فعلية؛ النص والأرقام ستختلف عندك.</sub>

وفي الطريق إليه تبني بيدك:

- **حلقة وكيل بلا ذكاء اصطناعي** لتفهم البنية قبل أن يدخلها النموذج.
- **أدوات آمنة من الصفر:** حاسبة بلا `eval`، وتاريخ ووقت، وقارئ ملفات في صندوق رمل، وحذف لا يتم إلا بموافقتك.
- **حلقة استخدام الأدوات مكتوبة يدوياً** سطراً سطراً.
- **«مساعد بحث»** يقرأ مستندات عربية محلية، ويخطط، ويتذكر المحادثة، ويتوقف بأمان، ويحسب كلفته، ويُتحقَّق من كل استشهاد في إجابته.
- **ميزة كاملة بالتطوير الموجّه بالمواصفات:** حاسبة فاتورة بالضريبة تمرّ بالدستور والمواصفات والخطة والمهام قبل أن تُكتب الشيفرة، وأداة تفحص المواصفات والمهام قبل البناء.
- **«باحثاً عن المهارات»:** مهارة تجد لوكيلك القدرة التي تنقصه، وترتّب النتائج بالثقة، ولا تثبّت شيئاً إلا بموافقتك.
- **خادم أدوات بمعيار MCP من الصفر:** يتكلم JSON-RPC عبر stdio، ويفحص كل طلب وحده، ويفرّق بين خطأ البروتوكول وخطأ الأداة، ووكيل يستعمل أدواته ولا ينفّذ شيئاً إلا بموافقتك.

## خريطة الدورة

| | # | الدرس | ما ستتعلمه | الحالة |
|:---:|:---:|---|---|:---:|
| <img src="assets/icons/setup.svg" width="32" height="32" alt=""> | 00 | [تجهيز بيئة العمل](docs/00-setup/README.md) | Python، ومفتاح API بأمان، والكلفة، وقواعد السلامة | **متاح** |
| <img src="assets/icons/agent.svg" width="32" height="32" alt=""> | 01 | [ما هو الوكيل؟](docs/01-what-is-an-agent/README.md) | الفرق بين النموذج وسير العمل والوكيل، وحلقة الإدراك والتفكير والفعل، ومتى لا تبني وكيلاً، وأول طلب | **متاح** |
| <img src="assets/icons/tools.svg" width="32" height="32" alt=""> | 02 | [الأدوات من الصفر](docs/02-tools/README.md) | تعريف الأدوات بمخطط JSON، والحلقة اليدوية، ومعالجة الأخطاء، وحراسة الأدوات الخطرة | **متاح** |
| <img src="assets/icons/research.svg" width="32" height="32" alt=""> | 03 | [أول وكيل حقيقي: «مساعد بحث»](docs/03-first-agent/README.md) | التخطيط، والذاكرة، وشروط التوقف، وحساب الكلفة، وفحص الاستشهادات | **متاح** |
| <img src="assets/icons/spec.svg" width="32" height="32" alt=""> | 04 | [التطوير الموجّه بالمواصفات](docs/04-spec-driven/README.md) | الدستور والمواصفات والخطة والمهام والتنفيذ مع وكيل البرمجة، ومسار إصلاح الأخطاء، وتقييم الفكرة قبل بنائها | **متاح** |
| <img src="assets/icons/skills.svg" width="32" height="32" alt=""> | 05 | [مهارات الوكيل الذكي](docs/05-agent-skills/README.md) | ما المهارة، وكيف يقرر الوكيل أن يحمّلها، وبناء مهارة تبحث عن المهارات وترتّبها بالثقة وتثبّتها بموافقتك | **متاح** |
| <img src="assets/icons/mcp.svg" width="32" height="32" alt=""> | 06 | [بروتوكول MCP: ابنِ خادم أدوات](docs/06-mcp/README.md) | خادم أدوات من الصفر بلا إطار عمل، ورسائل JSON-RPC عبر stdio، وبروتوكول بلا حالة، ونوعا الخطأ، وربط الخادم بوكيل Claude بموافقتك | **متاح** |
| <img src="assets/icons/memory.svg" width="32" height="32" alt=""> | 07 | [الذاكرة الطويلة والاسترجاع (RAG)](docs/07-memory-rag/README.md) | تقطيع المستندات، ومتجهات تبنيها بيدك، وبحث هجين بالكلمات والمتجهات، وميزانية السياق، واستشهاد بالمصدر بكتل `search_result`، وذاكرة طويلة لا تُكتب إلا بموافقتك وترفض الأسرار | **متاح** |
| <img src="assets/icons/eval.svg" width="32" height="32" alt=""> | 08 | [تقييم الوكلاء](docs/08-evaluation/README.md) | حالات ثابتة بوسوم، ومصحّح بفحوص ذرّية تختبره قبل الوكيل، وحزام قياس يعدّ الكلفة ويفصل أخطاء البنية، ونموذج حَكَم مُعايَر، وفاصل ثقة ومقارنة مزدوجة بين نسختين | **متاح** |
| <img src="assets/icons/security.svg" width="32" height="32" alt=""> | 09 | [أمان الوكلاء](docs/09-security/README.md) | بوّاب بين النموذج وكل أداة: أدوار بأقل صلاحية، وسماح أو سؤال أو رفض بخمس قواعد، والمزيج الخطر، وموافقة واعية، وتسوير النص الخارجي، وسجل مسلسل بلا أسرار، وفريق هجوم يعمل دون اتصال | **متاح** |
| <img src="assets/icons/multi.svg" width="32" height="32" alt=""> | 10 | [أنظمة الوكلاء المتعددين](docs/10-multi-agent/README.md) | متى تقسم العمل ومتى لا تقسمه، وخطة بمخرجات منظّمة تفحصها الشيفرة، وعمّال من وكيل الدرس 07 بسياق جديد ونموذج أرخص وقراءة فقط، وتوازٍ يعزل الفشل، وجمع من التقارير وحدها، وقياس الكلفة مقابل وكيل واحد | **متاح** |
| <img src="assets/icons/deploy.svg" width="32" height="32" alt=""> | 11 | [النشر والمراقبة](docs/11-deploy-monitor/README.md) | وكيل الدرس 07 خدمة ويب صغيرة: إعدادات تُفحص عند البدء، وأربعة حراس (الشكل، وحد لكل عضو، وميزانية يومية، ومهلة)، ورمز لكل فشل، وسطر سجل بلا نص السؤال، وp95 ونسبة الأخطاء والكلفة وتنبيهات نادرة | **متاح** |
| <img src="assets/icons/capstone.svg" width="32" height="32" alt=""> | 12 | [مشروع التخرّج](docs/12-capstone/README.md) | مساعد النادي في الخدمة من قطع الدورة دون إعادة كتابة: مواصفات تُفحص، ووكيل الدرس 07 مع سجل الدرس 09 داخل خدمة الدرس 11، وبوابة إصدار من ستة فحوص دون اتصال تقول «انشر» أو «لا تنشر»، وقواعد مكتوبة للإبقاء أو الرجوع، ومشروعك أنت | **متاح** |

كل درس فيه: شرح بالعربية الفصحى، ورسوم توضيحية، وشيفرة قابلة للتشغيل، و«أخطاء شائعة»، و«اختبر نفسك»، وتمارين بحلول منفصلة، ومصطلحات تُجمع في [المسرد](docs/glossary.md). وكل درس له نسخة إنجليزية كاملة.

## ابدأ في خمس دقائق

</div>
<div dir="ltr">

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: see docs/00-setup
pip install -r requirements-dev.txt

python -m pytest                          # all lessons, offline, no API key
python lessons/01/agent_loop_toy.py       # the agent loop, no API key

export ANTHROPIC_API_KEY="..."            # never write it in code
python lessons/02/tool_loop.py "كم يساوي ١٥٪ من ٢٤٨٠؟"
python lessons/03/research_agent.py
python lessons/04/spec_check.py lessons/04/example   # read the spec before building
python lessons/05/skill_finder.py "التاريخ الهجري"    # find a skill, install only on yes
python lessons/06/mcp_client.py                       # start an MCP server, list its tools
python lessons/07/rag_agent.py --search "أين أركن سيارتي؟"   # hybrid search, offline
python lessons/08/run_eval.py --smoke                 # test the grader before the agent
python lessons/09/redteam.py                          # attack the policy, offline
python lessons/10/contracts.py                        # the plan contract, offline
python lessons/11/monitor.py lessons/11/sample_log.jsonl   # a day of logs, offline
python lessons/12/release_gate.py                     # ship, or do not ship? offline
```

</div>
<div dir="rtl">

التفاصيل، وطريقة Windows، وحساب الكلفة، كلها في [الدرس 00](docs/00-setup/README.md).

## لمن هذه الدورة؟

- **للمبرمج الذي يعرف أساسيات Python** ويريد أن يفهم الوكلاء من الداخل، لا أن ينسخ إطار عمل جاهزاً.
- **لطالب الحاسب** الذي يبحث عن شرح عربي دقيق للمصطلحات، مع ذكر المصطلح الإنجليزي ليسهل عليه الرجوع إلى المراجع.
- **لقائد الفريق** الذي يريد أن يقرّر متى يستحق الوكيل كلفته، ومتى يكفي طلب واحد.

لا تحتاج خبرة سابقة في الذكاء الاصطناعي. تحتاج أن تكتب دالة في Python وتشغّل أمراً في الطرفية.

## كيف تدرس هذه الدورة؟

1. اقرأ الدرس، وشغّل الشيفرة، ثم غيّر فيها شيئاً وتوقّع النتيجة قبل التشغيل.
2. أجب عن «اختبر نفسك» دون أن تفتح الإجابات.
3. حلّ التمارين، ثم قارن بالحلول.
4. شغّل `python -m pytest` بعد كل تعديل.

> [!NOTE]
> **عن الأمثلة:** نستعمل مكتبة Anthropic الرسمية للغة Python ونماذج Claude، والنموذج الافتراضي `claude-opus-5-5`، ويمكن تغييره بمتغير البيئة `AGENT_MODEL`. المفاهيم نفسها (الحلقة، والأدوات، وشروط التوقف، والكلفة) عامة، وستجدها عند أي مزوّد نماذج آخر بأسماء مختلفة.

## بنية المستودع

| المجلد | ما فيه |
|---|---|
| `docs/` | نصوص الدروس بالعربية، والمسرد |
| `docs/en/` | النسخة الإنجليزية الكاملة بالبنية نفسها |
| `lessons/` | شيفرة كل درس، جاهزة للتشغيل |
| `solutions/` | حلول التمارين (حاول أولاً!) |
| `tests/` | اختبارات تعمل دون اتصال بعميل وهمي |
| `assets/` | الرسوم والبانر والأيقونات الأصلية (SVG) |

## إن نفعتك الدورة

إن وجدت في الدورة فائدة، فنجمة ⭐ على المستودع تساعد مبرمجين آخرين على الوصول إليها، وتخبرنا أن الدورة تستحق أن نواصل تحسينها. لا نطلب أكثر من ذلك، ولا نعد بشيء في مقابله.

## ساهم معنا

التصحيحات والتمارين الجديدة والأسئلة مرحّب بها. اقرأ [دليل المساهمة](CONTRIBUTING.md) و[ميثاق السلوك](CODE_OF_CONDUCT.md) قبل أن تبدأ.

### المساهمون

ستظهر هنا صور المساهمين بعد نشر المستودع. كن أول من يصحّح خطأً أو يضيف تمريناً.

<!--
بعد أن يصبح المستودع عاماً، أزل علامة التعليق عن السطر التالي:
<a href="https://github.com/MahsumahCloud/arabic-ai-agents/graphs/contributors"><img src="https://contrib.rocks/image?repo=MahsumahCloud/arabic-ai-agents" alt="المساهمون"></a>
-->

## أصالة المحتوى

كل نصوص هذه الدورة ورسومها وأمثلتها وتمارينها كُتبت من الصفر لهذه الدورة. ليست ترجمة لأي دورة أخرى ولا نقلاً منها. المستندات التجريبية في `lessons/03/corpus/` كُتبت أيضاً للدورة. إذا رأيت ما يخالف ذلك فأبلغنا.

## الترخيص

- **الشيفرة** (`lessons/` و`solutions/` و`tests/`): رخصة [MIT](LICENSE).
- **المحتوى المكتوب والرسوم**: رخصة [CC BY 4.0](LICENSE-content). يمكنك النسخ والتعديل والاستعمال بشرط ذكر المصدر.

## عن محسومة

<img src="assets/brand/mahsumah-stamp-ar.svg" alt="ختم محسومة: صُنع في محسومة" width="120" align="left">

أعدّ هذه الدورة فريق [محسومة](https://mahsumaah.sa). نبني منتجات سحابية وبرمجية، ونشارك ما نتعلّمه مفتوحاً، بالعربية أولاً.

<br clear="left">

<p align="center"><a href="https://mahsumaah.sa"><img src="assets/footer-ar.svg" width="100%" alt="دورة مفتوحة من فريق محسومة: mahsumaah.sa"></a></p>

---

<p align="center"><sub><a href="DISCLAIMER.md">إخلاء المسؤولية</a> · <a href="NOTICE.md">العلامات التجارية</a> · <a href="SECURITY.md">الأمان</a> · <a href="PRIVACY.md">الخصوصية</a> · <a href="LICENSE">الترخيص</a></sub></p>
<p align="center"><sub>© محسومة · <a href="https://mahsumaah.sa">mahsumaah.sa</a></sub></p>

</div>
