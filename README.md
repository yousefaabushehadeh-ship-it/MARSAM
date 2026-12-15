# سلس × المرسم (2026-11-29)

نسخة سلس الموحّدة (salas-unified) بهوية المرسم، شغّالة كاملة جوّا المتصفح كـ Artifact:
https://claude.ai/artifact/F4Se5fa91VKu8NTmUfKUHm

- السيرفر الحقيقي (Backend/src/index.ts) مبني للمتصفح: D1 على sql.js، R2 بالذاكرة + IndexedDB، الحالة محفوظة بمتصفح كل زائر.
- src/backend.ts + src/main.ts → out/salas-server.js (node build-server.mjs)
- src/shim.js: ينحط أول إشي بكل شاشة؛ يحوّل /api و /media للسيرفر بالصفحة الأم ويصلّح المسارات.
- src/host.html: الصفحة الرئيسية (تبويبات: الكل، الزبون، الكاشير، المطبخ، النادل، صاحب المحل).
- gen/menu.json (33 صنف، الأسعار تقريبية لأن صور المنيو كانت 112 بكسل)، gen/brand.json (أزرق #272D9D، ليموني #B3DC16)، gen/seed.mjs → gen/seed.sql.
- بناء التطبيقات: من salas-unified، VITE_DEMO=1، `npx vite build --base ./ --outDir <build>/<App>` لـ Client/Staff/Admin، ثم `python3 assemble.py`.
- تعديل واحد على كود الموحّدة (بنسخة العمل فقط): Client/src/components/menu/pages.tsx السطر 149 تبويبات "المشروبات / الأكل والحلويات" بدل "القهوة / الحلويات".
- مش موجود بالديمو: صانع المجسّم من الصور (photo3d، 17 ميجا)، الفيلم banner.mp4.

## نسخ المطاعم (2026-12-15)

نفس النسخة بتفتح لأي مطعم بالرابط `index.html?r=<slug>`: هويته ومنيوه وفرعه، وبياناته بالمتصفح لحالها.
المطاعم الجاهزة وطريقة إضافة مطعم جديد كل يوم: [restaurants/README.md](restaurants/README.md).
