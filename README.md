<div dir="rtl">

# NAVY: شركة تسويق كيخدمو فيها موظفين AI

## NAVY كتطبيق (نافذة بوحدها، ماشي براوزر)

1. فكي الضغط على الملف كامل (**Extract All**).
2. ف VS Code: **File > Open Folder**، وختاري المجلد `NAVY`.
3. حلي **Terminal > New Terminal** وكتبي:

</div>

```
python app.py
```

<div dir="rtl">

ولا دوبل كليك على `START_NAVY.bat`. خاص غير Python، ما كاين ما يتثبت معاه. النافذة كتتفتح ب Edge ولا Chrome لي عندك، بلا تابات وبلا شريط العنوان. ملي تسديها كيسد NAVY.

- أول مرة كتبان Demo. حطي المفتاح ف **Settings** باش تولي حقيقية.
- أول مرة تضغطي **Open in Gmail** غادي يطلب منك تدخلي ل Gmail ديال NAVY وسط هاد النافذة.
- البيانات ديال التطبيق بوحدها، ماشي هي ديال اللينك. باش تنقليها: **Save backup** ف اللينك، حطي المفتاح ف التطبيق، ومن بعد **Restore a backup**.
- البيانات كاينة ف `%LOCALAPPDATA%\NAVY`، برا المجلد. تقدري تبدلي المجلد بنسخة جديدة بلا ما يضيع والو.

## نسخة البراوزر (بلا تثبيت)

حلي https://hindtahri21-create.github.io/NAVY/ ف Chrome على PC ديالك. بلا مفتاح كتكون **Demo office** (شركات مخترعة). بالمفتاح كتولي حقيقية.

### البداية الحقيقية

1. مفتاح Gemini مجاني من https://aistudio.google.com/apikey
2. Gmail جديد خاص ب NAVY، وتكوني داخلة ليه ف نفس البراوزر.
3. **Settings**: المفتاح، سميتك، Gmail ديال NAVY، عنوان بريدي حقيقي، ورابط PayPal.me. من بعد **Check now**.
4. **Start work** مرة وحدة. الفريق كيكمل بوحدو حتى يوجدو 20 إيميل (كيتبدل من **Settings > Emails a day**)، وكيعاود يبدا ملي يكون شي ما يدار، حتى تضغطي **Stop work**. من بعد **Emails > Open in Gmail > Send**، ورجعي ضغطي **I sent it**.
5. كل نهار: **Settings > Save backup**. إلا تمسح البراوزر كيتمسح المكتب.

المفتاح ما يتحطش ف PC ديال الخدمة ولا فشي شات.

المكتب 3D: وركي على أي موظف باش تقربي ليه، تبدلي الستايل ديالو، تحركي الأغراض، وتلعبي معاه. **Sit at my desk** كتگلسك فالبيرو ديالك، ومنو كتتحكمي فالضو وكتراقبي الفريق. **Cafeteria** باش تحطي الماكلا.

الكود ديالها ف `docs/` (المكتب 3D ف `docs/office/`). إلا بدلتي `navy/config.py`، شغلي `python tools/build_web.py`.

النماذج البشرية مبنية على MakeHuman (CC0)، والمكتبة three.js (MIT).
الجلد والشعر واللحي والملابس من مكتبة مجتمع MakeHuman (CC0).

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

# النسخة القديمة (Python، بلا مكتب 3D)

## كيفاش تحلها أول مرة

1. فكي الضغط على الملف (Extract All)، وحلي المجلد `NAVY` ف VS Code من **File > Open Folder**.
2. خاص يكون عندك Python مثبت من [python.org](https://www.python.org/downloads/). فالتثبيت علّمي على **Add python.exe to PATH**.
3. دوبل كليك على `START_OLD_EDITION.bat`، ولا كتبي ف Terminal ديال VS Code:

</div>

```
.\START_OLD_EDITION.bat
```

<div dir="rtl">

كتحل نافذة بوحدها. أول مرة كتبان **Demo office** بشركات وأرقام مخترعة، باش تجربي كلشي بلا خطر.

## باش تولي حقيقية

حلي الملف `.env` (كيتصاوب بوحدو أول مرة)، كتبي القيم مورا علامة `=`، سجلي، وعاودي شغلي NAVY.

| السطر | منين كتجيبيه |
|---|---|
| `GEMINI_API_KEY` | مجاني من https://aistudio.google.com/apikey |
| `GROQ_API_KEY` | احتياطي ومجاني، ماشي ضروري: https://console.groq.com/keys |
| `GMAIL_ADDRESS` | Gmail جديد خاص ب NAVY |
| `GMAIL_APP_PASSWORD` | شعلي التحقق بخطوتين، ومن بعد https://myaccount.google.com/apppasswords |
| `BUSINESS_ADDRESS` | عنوان بريدي حقيقي. كيبان فآخر كل إيميل |
| `PAYPAL_LINK` | الرابط ديال PayPal.me ديالك |

المفاتيح ما تصيفطيهم لحتى واحد، وما تحطيهمش فشي شات.

من بعد: **Settings > Send test**. الإرسال للشركات كيبقى مسدود حتى يوصلك الإيميل ديال التجربة.

## النهار العادي

1. **Start work**: الفريق كيقلب على الشركات، كيحدد الثمن، كيكتب وكيراجع.
2. **Emails**: قراي وضغطي **Approve** ولا **Refuse**.
3. ملي يجاوبو: **Interested**، ومن بعد **Deposit received** ملي توصلك الفلوس ف PayPal.
4. الشيفت اللي مورا كيصاوب مسودة الموقع. ضغطي **Copy brief for Claude**، لصقيه ف Claude، وحطي النتيجة ف `clients/<اسم الكليان>/final/index.html`.
5. **Client has it**، ومن بعد **Balance received**.

## شنو خاصك تعرفي

- الفريق كيخدم غير ملي يكون ال PC شاعل و Terminal محلول. **Auto** كيدير شيفت كل 4 سوايع.
- البلدان اللي فيها **Emails locked**: شوفي القانون ديالهم قبل ما تضغطي **I checked the rules**. الفريق كيوجد النص وتقدري تستعمليه ففورم الاتصال ديالهم.
- NAVY ما كيشوفش الحساب ديال PayPal. الفلوس اللي كتبان هي اللي أكدتيها انتي.
- الأثمنة، الأسواق، الرتب والنقط كيتبدلو من `navy/config.py`.
- البيانات كاينة ف `data/` و `clients/`. ديري منهم نسخة احتياطية.

بيانات الشركات: OpenStreetMap contributors (ODbL).

</div>

الأصوات تسجيلات حقيقية CC0: Meta Open Sound، Kenney Impact وRPG Audio، وLavender CC0 sounds وpacks CC0 أخرى من free-sfx-library.
أصوات الموظفين مولدة بـ Kokoro 82M (Apache 2.0).
موسيقى Red Night: Lost and Found - Lounge (BB, Lavender CC0 sounds).
