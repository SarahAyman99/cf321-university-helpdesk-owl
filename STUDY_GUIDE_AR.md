# دليل المذاكرة للمناقشة

## 1) الفكرة بجملة واحدة
نظام Help Desk لجامعتنا (LMS، الإيميل، SIS ويب وموبايل، الحضور الورقي). اليوزر يبلّغ عن مشكلة، والـ Reasoner يستنتج لوحده: **أي فريق مسؤول؟ الأولوية إيه؟ هل السبب عطل أكبر؟ هل الفريق مش متاح فنصعّد؟**
البيانات تخيلية (أسماء الفرق مثلاً)، والخدمات حقيقية من جامعتنا.

## 2) المفاهيم الأساسية
- **Ontology**: وصف منظم للمجال = Classes (أنواع) + Properties (علاقات) + Individuals (أمثلة).
- **Reasoner (HermiT)**: بيطبق المنطق ويطلّع معلومات جديدة ما كتبناهاش (Inferred) ويتأكد إن مفيش تناقض.
- **Asserted vs Inferred**: Asserted = أنا كتبتها. Inferred = الـ Reasoner استنتجها (بالأصفر في Protégé).
- **Object property** تربط فردين. **Data property** تربط فرد بقيمة (severity=4).
- **Disjoint**: مينفعش فرد يكون في كلاسين مع بعض، ولو حصل = Inconsistent.
- **Defined class (Equivalent To)**: أي فرد يحقق الشرط يتصنف تلقائي فيها.
- **Subclass**: LoginProblem ⊑ AccessProblem، فأي LoginProblem هي AccessProblem تلقائي.
- **Open World**: اللي مش مكتوب = مجهول، مش غلط. عشان كده الأعطال والفرق غير المتاحة لازم تتسجل كـ fact صريح (isDown=true).

## 3) أهم 3 حاجات في المشروع (اللي هتشرحيهم)
**أ) Property Chain للتعيين** `affectsService ∘ supportedBy → assignedTo`
التذكرة بتأثر على خدمة، والخدمة بيدعمها فريق ⇒ التذكرة للفريق ده.
مثال: T1 على LMS، LMS بيدعمها ApplicationsTeam ⇒ T1 → ApplicationsTeam.

**ب) Transitive property للاعتماد** `dependsOn` (متعدّية)
CampusNetwork ← SSO ← LMS. لو A تعتمد على B وB على C ⇒ A تعتمد على C تلقائيًا.
`AffectedService ≡ Service and dependsOn some DownService`
لو علّمنا CampusNetwork عطلانة (isDown=true) ⇒ SSO وWiFi ثم LMS وSIS وEmail ثم تطبيق SIS كلهم يتصنفوا متأثرين، وتذاكرهم تبقى OutageRelated وأولوية عالية. (ده استنتاج متسلسل، هو الجزء المبتكر.)
وكمان `mayInvolveTeam` (chain من 3 خطوات) بيقول مين الفرق اللي ممكن يكون السبب الأصلي عندها.

**ج) أولوية متعددة العوامل** `HighPriorityTicket` = اتحاد (Union) من:
- `UrgentTicket`: خدمة حرجة (مستوى ≥ 4) وخطورة ≥ 3. (Datatype restriction)
- `FinalsCriticalTicket`: بلّغ في فترة الفاينل والخدمة (SIS) حرجة وقت الفاينل. (جدول الفاينل على SIS)
- `GradesCriticalTicket`: نفس الفكرة في فترة نزول الدرجات.
- `InstructorCriticalTicket`: دكتور بيبلّغ عن خدمة حرجة.
- `OutageRelatedTicket`: مرتبطة بعطل.

وفيه كمان: **التصعيد** `EscalatedTicket` (assignedTo some UnavailableTeam) مع chain `assignedTo ∘ backupTeam → escalationTeam`، و**الحضور الورقي** `ManualProcessTicket` (خدمة غير رقمية ⇒ تروح للمكتب الأكاديمي).

## 4) ديمو المناقشة (بالترتيب)
1. Protégé → افتحي helpdesk.owl → Reasoner HermiT → Start reasoner.
2. اشرحي `T1_LMS_Login`: الحقائق، الـ axiom (chain)، النتيجة `assignedTo ApplicationsTeam`.
3. DL Query: `HighPriorityTicket` ⇒ T3 وT4 فقط، واشرحي ليه.
4. **غيّري fact**: على `CampusNetwork` حطي `isDown = true` ⇒ Start reasoner ⇒ `AffectedService` فيها 6 خدمات ⇒ `OutageRelatedTicket`.
5. التطبيق: قدّمي تذكرة على SIS_Portal في فترة الفاينل ⇒ HIGH. اضغطي Mark DOWN على CampusNetwork ⇒ التذاكر تتلوّن ويظهر السبب الأصلي. اعملي ApplicationsTeam unavailable ⇒ ظهرت "escalated to ITServiceDesk".

## 5) أسئلة متوقعة
- **ليه استخدمتوا Reasoner مش if/else في الكود؟** القواعد في الـ Ontology: بنغيّر البيانات أو التعريف بدون ما نعدّل كود، والـ Reasoner بيكتشف التناقضات ويطبق الاستنتاج المتسلسل.
- **إيه الفرق بين Subclass و Equivalent؟** Subclass اتجاه واحد (الابن ⇒ الأب). Equivalent اتجاهين: الشرط نفسه بيصنّف الفرد.
- **ليه T1 مش Urgent؟** LMS حرجة (4) بس severity=2 (الشرط ≥ 3) ⇒ Critical بس مش Urgent.
- **ليه ميتحسبش الحضور الورقي كعطل؟** لأنه NonDigitalService، مفيش dependsOn، فمش بيتأثر بالأعطال (TC9).
- **ليه isDown و unavailable محتاجين تتسجلوا؟** Open World: الـ Reasoner مبيفترضش إن حاجة عطلانة.
- **ليه assignedTo مش Functional؟** خدمة ممكن يدعمها أكتر من فريق.
- **الـ Reasoner اتأكد إن الـ Ontology سليمة إزاي؟** Consistency check، واثبتناها بـ TC14 (Service وSupportTeam مع بعض ⇒ Inconsistent).
- **التطبيق بيستخدم الـ Reasoner إزاي؟** كل تغيير: بيبني Ontology جديدة من الحقائق ⇒ يشغل HermiT ⇒ يقرا assignedTo والكلاسات المستنتجة ⇒ يعيّن ويرتب التذاكر.
- **الأصالة؟** الأولوية بحسب فترة الامتحانات ونوع المستخدم، وانتشار الأعطال عبر الاعتماد المتسلسل، والتصعيد التلقائي، والتعامل مع العمليات الورقية.

## 6) قبل اليوم
- Java مثبت، وجرّبي `python tests/run_tests.py` و`python app/app.py`.
- اكتبي الأسماء والأرقام الجامعية في README.
- لو الدكتور سأل عن حاجة مش فاهماها: قولي الفكرة اللي فهمتيها وارجعي لجدول الاختبارات (كل حالة فيها input/expected/actual).
