# عدّاد النقرات — Cloudflare Worker + D1

عدّاد مجهول لنقرات الاتصال والواتساب والخريطة في دليل تطوان. لا كوكيز، لا عنوان IP، لا معرّف زائر: صف واحد لكل نقرة فيه **النشاط + نوع النقرة + اليوم** فقط.

## لماذا Cloudflare

- الخطة المجانية تسمح بالاستخدام التجاري: 100,000 طلب يوميا للـWorker، وD1 مجانا حتى 500 ميغا و5 ملايين قراءة يوميا.
- العدّاد عندنا لا عند طرف ثالث: لا سكربت خارجي في الصفحة، والبيانات تحت سيطرتنا، ونفس الشيء يصلح لاحقا لـSupabase بنفس شكل الحدث.
- بديل جاهز: GoatCounter (مجاني، بلا كوكيز، وشروطه الحالية تسمح باستخدام «small-to-medium business») لكنه سكربت خارجي، ولوحة أرقامه ليست صفحة عندنا.

## النشر (خمس دقائق، مرة واحدة)

```bash
npm i -g wrangler
wrangler login                                  # بحساب Cloudflare المجاني
wrangler d1 create dalil-tetouan                # انسخ database_id إلى wrangler.toml
wrangler d1 execute dalil-tetouan --file=./schema.sql --remote
wrangler deploy
wrangler secret put STATS_TOKEN                 # كلمة سرية طويلة، لحماية /stats
```

ثم ضع عنوان العامل في `config.json` بالجذر:

```json
"counter_endpoint": "https://dalil-tetouan-counter.<account>.workers.dev"
```

وأعد بناء الموقع. ما دام `counter_endpoint` فارغا، لا تُرسل أي نقرة ولا يُحمّل أي سكربت خارجي.

## قراءة الأرقام

```bash
curl "https://<worker>/stats?token=$STATS_TOKEN&b=kaza-mdynh-sna"
```

`tools/stats.py` في الجذر يسحب كل الأرقام ويكتب `stats.json`، والبناء ينتج منه صفحة أرقام لكل نشاط عنده بيانات.
