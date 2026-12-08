import React, { useState } from 'react';
import { 
  Library, 
  BookOpen, 
  Gavel, 
  FileText, 
  Search, 
  Download, 
  ChevronRight, 
  ExternalLink,
  Bookmark,
  CheckCircle2,
  Printer
} from 'lucide-react';
import { Language } from '../types';

interface LegalLibraryProps {
  language: Language;
}

interface LawText {
  id: string;
  title: string;
  arabicTitle: string;
  category: string;
  articlesCount: number;
  promulgation: string;
  sampleArticle: {
    number: string;
    text: string;
    arabicText: string;
  };
}

interface CaseLawItem {
  id: string;
  dossierNumber: string;
  arretNumber: string;
  date: string;
  chamber: string;
  principle: string;
  arabicPrinciple: string;
}

interface LegalTemplate {
  id: string;
  title: string;
  category: string;
  format: string;
  description: string;
  previewText: string;
}

export const LegalLibrary: React.FC<LegalLibraryProps> = ({ language }) => {
  const isAr = language === 'ar';

  const [activeTab, setActiveTab] = useState<'laws' | 'caselaw' | 'templates'>('laws');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLawId, setSelectedLawId] = useState<string>('doc');
  const [selectedTemplate, setSelectedTemplate] = useState<LegalTemplate | null>(null);

  const lawCodes: LawText[] = [
    {
      id: 'doc',
      title: 'Dahir formant Code des Obligations et des Contrats (D.O.C)',
      arabicTitle: 'ظهير الالتزامات والعقود (ق.ل.ع)',
      category: isAr ? 'القانون المدني العام' : 'Droit Civil Général',
      articlesCount: 1250,
      promulgation: '12 août 1913 (9 Ramadan 1331)',
      sampleArticle: {
        number: 'Article 230',
        text: 'Les obligations contractuelles valablement formées tiennent lieu de loi à ceux qui les ont faites, et ne peuvent être révoquées que de leur consentement mutuel ou dans les cas prévus par la loi.',
        arabicText: 'الالتزامات التعاقدية المنشأة على وجه صحيح تقوم مقام القانون بالنسبة إلى منشئيها، ولا يجوز إلغاؤها إلا برضاهما معاً أو في الحالات التي يقررها القانون.',
      },
    },
    {
      id: 'moudawana',
      title: 'Code de la Famille (Moudawana)',
      arabicTitle: 'مدونة الأسرة المغربية (القانون رقم 70.03)',
      category: isAr ? 'الأحوال الشخصية والأسرة' : 'Statut Personnel & Famille',
      articlesCount: 400,
      promulgation: '3 février 2004 (Loi n° 70.03)',
      sampleArticle: {
        number: 'Article 322',
        text: 'La dévolution de la succession s’opère par l’effet de la loi ou par testament. Les causes de vocation héréditaire sont la parenté et les liens conjugaux.',
        arabicText: 'أسباب الإرث كالقرابة والزوجية أسباب شرعية لا تكتسب بالتزام ولا بوصية، فليس لوارث إسقاط حقه في الإرث قبل ثبوته ولا التنازل عنه للغير.',
      },
    },
    {
      id: 'loi4916',
      title: 'Loi n° 49-16 relative aux Baux Commerciaux',
      arabicTitle: 'القانون رقم 49.16 المتعلق بكراء العقارات التجارية',
      category: isAr ? 'القانون التجاري والعقاري' : 'Baux & Droit Commercial',
      articlesCount: 38,
      promulgation: '11 août 2016 (B.O. n° 6490)',
      sampleArticle: {
        number: 'Article 8',
        text: 'Ne donne pas lieu à indemnité d’éviction le refus de renouvellement fondé sur le défaut de paiement de trois termes de loyer après mise en demeure restée infructueuse pendant 15 jours.',
        arabicText: 'لا يلزم المكري بأداء أي تعويض للمكتري مقابل الإفراغ إذا لم يؤد المكتري الوجيبة الكرائية داخل أجل خمسة عشر يوماً من تاريخ توصله بالإنذار، وكان مجموع ما بذمته ثلاثة أشهر على الأقل.',
      },
    },
    {
      id: 'travail',
      title: 'Code du Travail Marocain',
      arabicTitle: 'مدونة الشغل المغربية (القانون رقم 65.99)',
      category: isAr ? 'القانون الاجتماعي والشغل' : 'Droit Social & Travail',
      articlesCount: 589,
      promulgation: '11 septembre 2003 (Loi n° 65.99)',
      sampleArticle: {
        number: 'Article 62',
        text: 'Avant le licenciement du salarié, celui-ci doit pouvoir être entendu par l’employeur assisté d’un délégué des salariés dans un délai de 8 jours suivant la constatation de la faute grave.',
        arabicText: 'يجب، قبل فصل الأجير، أن تتاح له فرصة الدفاع عن نفسه بالاستماع إليه من طرف المشغل أو من ينوب عنه بحضور مندوب الأجراء داخل أجل ثمانية أيام من تاريخ معاينة الخطأ الجسيم.',
      },
    },
    {
      id: 'loi9517',
      title: 'Loi n° 95-17 sur l’Arbitrage et la Médiation Conventionnelle',
      arabicTitle: 'القانون رقم 95.17 المتعلق بالتحكيم والوساطة الاتفاقية',
      category: isAr ? 'الوساطة والمساطر البديلة' : 'Modes Alternatifs de Règlement des Conflits',
      articlesCount: 102,
      promulgation: '24 mai 2022 (Dahir n° 1-22-34)',
      sampleArticle: {
        number: 'Article 85',
        text: 'Le procès-verbal de transaction issu de la médiation a force exécutoire entre les parties dès son visa ou ordonnance d’exequatur rendue par le président du tribunal compétent.',
        arabicText: 'يكتسي محضر الصلح المبرم في إطار الوساطة الاتفاقية قوة الشيء المقضي به، ويذيَّل بالصيغة التنفيذية بأمر من رئيس المحكمة المختصة محلياً ونوعياً.',
      },
    },
  ];

  const caseLaws: CaseLawItem[] = [
    {
      id: 'arr_1',
      dossierNumber: 'Dossier Civil n° 2024/1/1/4120',
      arretNumber: 'Arrêt n° 148 du 15 Janvier 2025',
      date: '15/01/2025',
      chamber: isAr ? 'الغرفة المدنية — محكمة النقض بالرباط' : 'Chambre Civile — Cour de Cassation',
      principle: 'La mise en demeure adressée au locataire commercial sans respecter le délai légal impératif de 15 jours fixé par l’article 26 de la Loi 49-16 est frappée de nullité absolue.',
      arabicPrinciple: 'الإنذار الموجه للمكتري التجاري دون احترام الأجل القانوني الآمر المحدد في 15 يوماً طبقاً للمادة 26 من القانون 49-16 يقع باطلاً بطلاناً مطلقاً ولا ينتج أي أثر قانوني.',
    },
    {
      id: 'arr_2',
      dossierNumber: 'Dossier Social n° 2024/5/2/890',
      arretNumber: 'Arrêt n° 632 du 20 Février 2025',
      date: '20/02/2025',
      chamber: isAr ? 'الغرفة الاجتماعية — محكمة النقض' : 'Chambre Sociale — Cour de Cassation',
      principle: 'Le défaut de tenue de la séance d’audition prévue par l’article 62 du Code du Travail prive le licenciement de sa régularité de forme et confère au salarié droit aux indemnités de licenciement abusif.',
      arabicPrinciple: 'عدم إجراء جلسة الاستماع المنصوص عليها في المادة 62 من مدونة الشغل يجعل مسطرة الفصل باطلة شكلاً ويخول الأجير حق الاستفادة من تعويضات الفصل التعسفي بقوة القانون.',
    },
    {
      id: 'arr_3',
      dossierNumber: 'Dossier Statut Personnel n° 2023/2/1/154',
      arretNumber: 'Arrêt n° 204 du 10 Décembre 2024',
      date: '10/12/2024',
      chamber: isAr ? 'غرفة الأحوال الشخصية والميراث — محكمة النقض' : 'Chambre du Statut Personnel — Cour de Cassation',
      principle: 'En présence d’une fille unique et de la mère du défunt sans descendant mâle, la réduction proportionnelle des parts s’applique selon les règles strictes de l’Awl (Livre VI Moudawana).',
      arabicPrinciple: 'في حالة اجتماع البنت الوحيدة والأم والزوجة دون عاصب ذكر، تطبق قواعد العول الحسابية في قسمة التركة حفاظاً على التوازن التناسبي للفرائض المنصوص عليها في مدونة الأسرة.',
    },
  ];

  const templates: LegalTemplate[] = [
    {
      id: 'tpl_bail',
      title: isAr ? 'نموذج عقد كراء تجاري نموذجي (طبقاً للقانون 49-16)' : 'Modèle de Contrat de Bail Commercial (Loi 49-16)',
      category: isAr ? 'عقود تجارية وعقارية' : 'Contrats Commerciaux',
      format: 'DOCX / PDF',
      description: isAr ? 'صيغة قانونية محكمة متضمنة لبنود الوفاء، مراجعة السومة الكرائية وشرط الفسخ الرضائي' : 'Contrat rédigé avec clause résolutoire encadrée, révision triennale et dépôt de garantie conforme',
      previewText: isAr
        ? "عقد كراء تجاري\nبين الموقعين أسفله:\nالطرف الأول (المكري):\nالطرف الثاني (المكتري):\nالمادة 1: محل الكراء وتخصيصه التجاري...\nالمادة 2: الوجيبة الكرائية ومراجعتها طبقاً للقانون 49-16...\nالمادة 3: أجل الإنذار والشرط الفاسخ..."
        : "CONTRAT DE BAIL COMMERCIAL\nEntre les soussignés :\nLe Bailleur :\nLe Preneur :\nArticle 1 : Désignation des lieux loués\nArticle 2 : Destination et activités autorisées\nArticle 3 : Loyer et révision légale triennale\nArticle 4 : Clause résolutoire et mise en demeure...",
    },
    {
      id: 'tpl_cdi',
      title: isAr ? 'نموذج عقد شغل غير محدد المدة (CDI)' : 'Modèle de Contrat de Travail à Durée Indéterminée (CDI)',
      category: isAr ? 'عقود الشغل والتشغيل' : 'Droit du Travail',
      format: 'DOCX / PDF',
      description: isAr ? 'عقد شغل نموذجي متوافق مع المادة 15 من مدونة الشغل والالتزام بالتصريح لدى CNSS' : 'Modèle conforme aux articles 15 et suivants du Code du Travail avec période d’essai et clause de confidentialité',
      previewText: isAr
        ? "عقد شغل غير محدد المدة (CDI)\nبين المشغل والأجير...\nالمادة 1: الصفة والمنصب الوظيفي...\nالمادة 2: فترة الاختبار والأجر الأساسي...\nالمادة 3: ساعات العمل والامتيازات الاجتماعية (CNSS/AMO)..."
        : "CONTRAT DE TRAVAIL À DURÉE INDÉTERMINÉE (CDI)\nEntre la Société et le Salarié :\nArticle 1 : Fonctions et qualification\nArticle 2 : Période d’essai et rémunération brute\nArticle 3 : Durée du travail et affiliations sociales...",
    },
    {
      id: 'tpl_sommation',
      title: isAr ? 'نموذج إنذار بالأداء والإفراغ بواسطة مفوض قضائي' : 'Modèle de Sommation de Payer par Huissier de Justice',
      category: isAr ? 'مساطر التنفيذ والتبليغ' : 'Actes de Procédure',
      format: 'PDF',
      description: isAr ? 'إنذار رسمي للوفاء بالديون الكرائية أو التعاقدية خلال أجل 15 يوماً' : 'Mise en demeure préalable obligatoire avec notification régulière de commissaire de justice',
      previewText: isAr
        ? "إنذار بالأداء بواسطة مفوض قضائي\nبطلب من العارض(ة)...\nنوجه للمطلوب إنذاراً بالوفاء بمبلغ... درهم داخل أجل 15 يوماً من تاريخ التبليغ تحت طائلة اللجوء إلى القضاء..."
        : "SOMMATION DE PAYER SOUS QUINZAINE\nÀ la requête de :\nNotification signifiée à personne par Commissaire de Justice :\nInjonction de régler la somme de ... MAD dans un délai impératif de 15 jours...",
    },
  ];

  const selectedLaw = lawCodes.find(l => l.id === selectedLawId) || lawCodes[0];

  return (
    <div style={{ maxWidth: 1140, margin: '24px auto', padding: '0 16px' }}>
      <div style={{
        backgroundColor: '#ffffff',
        borderRadius: 12,
        border: '1px solid var(--border-subtle)',
        boxShadow: '0 4px 16px rgba(0,0,0,0.04)',
        padding: 32,
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '2px solid var(--border-subtle)',
          paddingBottom: 18,
          marginBottom: 24,
          flexWrap: 'wrap',
          gap: 12,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              backgroundColor: 'var(--primary-navy)',
              color: 'var(--legal-gold)',
              padding: 10,
              borderRadius: 8,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              <Library size={26} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                  {isAr ? 'الخزانة القانونية والقضائية المغربية' : 'Bibliothèque Juridique & Jurisprudence du Maroc'}
                </h2>
                <span style={{
                  backgroundColor: '#fef3c7',
                  color: '#b45309',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: 12,
                  border: '1px solid #fde68a',
                }}>
                  {isAr ? 'النصوص الرسمية' : 'Textes Officiels'}
                </span>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                {isAr
                  ? 'مرجع موحد لقوانين المملكة، قرارات محكمة النقض ونماذج المحررات والعقود القانونية الجاهزة'
                  : 'Corpus législatif consolidé, arrêts de principe de la Cour de Cassation et modèles contractuels'}
              </p>
            </div>
          </div>
        </div>

        {/* Search Bar */}
        <div style={{ position: 'relative', marginBottom: 20 }}>
          <Search size={18} color="#94a3b8" style={{
            position: 'absolute',
            top: '50%',
            transform: 'translateY(-50%)',
            [isAr ? 'right' : 'left']: 14,
          }} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={isAr ? 'ابحث عن مادة، نص قانوني، رقم قرار نقض أو نموذج عقد...' : 'Rechercher un article, un code, un arrêt de cassation ou un contrat modèle...'}
            style={{
              width: '100%',
              padding: '11px 16px',
              paddingInlineStart: 42,
              borderRadius: 8,
              border: '1px solid #cbd5e1',
              fontSize: 13.5,
              backgroundColor: '#f8fafc',
            }}
          />
        </div>

        {/* Main Tabs: Laws / Case Law / Templates */}
        <div style={{ display: 'flex', gap: 8, marginBottom: 24, borderBottom: '1px solid #e2e8f0', paddingBottom: 6 }}>
          <button
            onClick={() => setActiveTab('laws')}
            style={{
              padding: '8px 16px',
              borderRadius: 6,
              fontSize: 13,
              fontWeight: 600,
              backgroundColor: activeTab === 'laws' ? 'var(--primary-navy)' : 'transparent',
              color: activeTab === 'laws' ? '#ffffff' : '#64748b',
              border: 'none',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <BookOpen size={15} color={activeTab === 'laws' ? 'var(--legal-gold)' : '#64748b'} />
            <span>{isAr ? 'النصوص والمدونات القانونية' : 'Codes & Textes de Lois'}</span>
          </button>

          <button
            onClick={() => setActiveTab('caselaw')}
            style={{
              padding: '8px 16px',
              borderRadius: 6,
              fontSize: 13,
              fontWeight: 600,
              backgroundColor: activeTab === 'caselaw' ? 'var(--primary-navy)' : 'transparent',
              color: activeTab === 'caselaw' ? '#ffffff' : '#64748b',
              border: 'none',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <Gavel size={15} color={activeTab === 'caselaw' ? 'var(--legal-gold)' : '#64748b'} />
            <span>{isAr ? 'قرارات محكمة النقض (اجتهاد قضائي)' : 'Jurisprudence (Cour de Cassation)'}</span>
          </button>

          <button
            onClick={() => setActiveTab('templates')}
            style={{
              padding: '8px 16px',
              borderRadius: 6,
              fontSize: 13,
              fontWeight: 600,
              backgroundColor: activeTab === 'templates' ? 'var(--primary-navy)' : 'transparent',
              color: activeTab === 'templates' ? '#ffffff' : '#64748b',
              border: 'none',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <FileText size={15} color={activeTab === 'templates' ? 'var(--legal-gold)' : '#64748b'} />
            <span>{isAr ? 'نماذج العقود والمحررات الرسمية' : 'Modèles d’Actes & Contrats'}</span>
          </button>
        </div>

        {/* Tab 1: Laws Explorer */}
        {activeTab === 'laws' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 20 }}>
            {/* List of Codes */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {lawCodes
                .filter(l => l.title.toLowerCase().includes(searchQuery.toLowerCase()) || l.arabicTitle.includes(searchQuery))
                .map((law) => {
                  const isSelected = law.id === selectedLawId;
                  return (
                    <div
                      key={law.id}
                      onClick={() => setSelectedLawId(law.id)}
                      style={{
                        padding: 14,
                        borderRadius: 8,
                        border: isSelected ? '2px solid var(--legal-gold)' : '1px solid #e2e8f0',
                        backgroundColor: isSelected ? '#fffbeb' : '#ffffff',
                        cursor: 'pointer',
                        transition: 'all 0.2s',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                        <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--legal-gold)' }}>
                          {law.category}
                        </span>
                        <span style={{ fontSize: 10.5, color: '#64748b', backgroundColor: '#f1f5f9', padding: '2px 6px', borderRadius: 4 }}>
                          {law.articlesCount} {isAr ? 'مادة' : 'articles'}
                        </span>
                      </div>
                      <h4 style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--primary-navy)', margin: '0 0 4px' }}>
                        {isAr ? law.arabicTitle : law.title}
                      </h4>
                      <div style={{ fontSize: 11, color: '#94a3b8' }}>{law.promulgation}</div>
                    </div>
                  );
                })}
            </div>

            {/* Selected Law Reader */}
            <div style={{
              backgroundColor: '#f8fafc',
              border: '1px solid #cbd5e1',
              borderRadius: 8,
              padding: 20,
            }}>
              <div style={{ borderBottom: '1px solid #e2e8f0', paddingBottom: 12, marginBottom: 16 }}>
                <span style={{ fontSize: 11, color: '#0369a1', fontWeight: 700, textTransform: 'uppercase' }}>
                  {selectedLaw.category}
                </span>
                <h3 style={{ fontSize: 16, fontWeight: 800, color: 'var(--primary-navy)', margin: '4px 0' }}>
                  {isAr ? selectedLaw.arabicTitle : selectedLaw.title}
                </h3>
                <div style={{ fontSize: 12, color: '#64748b' }}>
                  {selectedLaw.promulgation} • {selectedLaw.articlesCount} {isAr ? 'فصل ومادة قانونية' : 'articles'}
                </div>
              </div>

              {/* Sample Article Box */}
              <div style={{
                backgroundColor: '#ffffff',
                border: '1px solid #e2e8f0',
                borderInlineStart: '4px solid #059669',
                borderRadius: 6,
                padding: 16,
                marginBottom: 16,
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: '#059669' }}>
                    {selectedLaw.sampleArticle.number}
                  </span>
                  <Bookmark size={14} color="#059669" />
                </div>
                <p style={{ fontSize: 13.5, lineHeight: 1.8, color: '#0f172a', margin: 0 }}>
                  {isAr ? selectedLaw.sampleArticle.arabicText : selectedLaw.sampleArticle.text}
                </p>
              </div>

              <div style={{
                padding: 12,
                borderRadius: 6,
                backgroundColor: '#eff6ff',
                border: '1px solid #bfdbfe',
                fontSize: 12,
                color: '#1e40af',
                lineHeight: 1.5,
              }}>
                ℹ️ {isAr 
                  ? 'جميع مواد هذا القانون مفهرسة ومتاحة للبحث الفوري الدلالي عبر محرك المستشار RAG.' 
                  : 'L’intégralité de ce code est indexée dans le moteur vectoriel Astra DB d’AL-MOUSTACHAR.'}
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Case Law (Cour de Cassation) */}
        {activeTab === 'caselaw' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {caseLaws.map((cl) => (
              <div
                key={cl.id}
                style={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e2e8f0',
                  borderInlineStart: '4px solid var(--primary-navy)',
                  borderRadius: 8,
                  padding: 18,
                  boxShadow: '0 1px 3px rgba(0,0,0,0.03)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8, marginBottom: 8 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--legal-gold)', display: 'flex', alignItems: 'center', gap: 6 }}>
                    <Gavel size={14} />
                    <span>{cl.chamber}</span>
                  </span>
                  <span style={{ fontSize: 11.5, color: '#64748b', fontWeight: 600 }}>
                    {cl.arretNumber} • {cl.date}
                  </span>
                </div>

                <div style={{ fontSize: 12, color: '#0369a1', fontWeight: 600, marginBottom: 8 }}>
                  {cl.dossierNumber}
                </div>

                <div style={{
                  backgroundColor: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 6,
                  padding: 14,
                  fontSize: 13.5,
                  lineHeight: 1.7,
                  color: '#0f172a',
                }}>
                  <strong>{isAr ? 'المبدأ القضائي المستخلص:' : 'Principe de Droit Déduit :'}</strong>{' '}
                  {isAr ? cl.arabicPrinciple : cl.principle}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Tab 3: Legal Templates */}
        {activeTab === 'templates' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 18 }}>
            {templates.map((tpl) => (
              <div
                key={tpl.id}
                style={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e2e8f0',
                  borderRadius: 8,
                  padding: 20,
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.03)',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                    <span style={{ fontSize: 11, fontWeight: 700, color: '#059669', textTransform: 'uppercase' }}>
                      {tpl.category}
                    </span>
                    <span style={{ fontSize: 10, fontWeight: 700, backgroundColor: '#f1f5f9', color: '#475569', padding: '2px 6px', borderRadius: 4 }}>
                      {tpl.format}
                    </span>
                  </div>

                  <h4 style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', margin: '0 0 6px' }}>
                    {tpl.title}
                  </h4>
                  <p style={{ fontSize: 12.5, color: '#64748b', margin: '0 0 14px', lineHeight: 1.5 }}>
                    {tpl.description}
                  </p>

                  <div style={{
                    backgroundColor: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 6,
                    padding: 10,
                    fontSize: 12,
                    fontFamily: 'monospace',
                    whiteSpace: 'pre-wrap',
                    color: '#334155',
                    marginBottom: 16,
                  }}>
                    {tpl.previewText}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 10 }}>
                  <button
                    type="button"
                    onClick={() => {
                      const printWindow = window.open('', '_blank');
                      if (printWindow) {
                        printWindow.document.write(`
                          <html dir="${isAr ? 'rtl' : 'ltr'}">
                          <head><title>${tpl.title}</title><style>body{font-family:sans-serif;margin:40px;white-space:pre-wrap;line-height:1.8;}</style></head>
                          <body><h2>${tpl.title}</h2><hr/><p>${tpl.previewText}</p><script>window.onload=function(){window.print();}</script></body>
                          </html>
                        `);
                        printWindow.document.close();
                      }
                    }}
                    style={{
                      flex: 1,
                      padding: '8px 12px',
                      borderRadius: 6,
                      backgroundColor: 'var(--primary-navy)',
                      color: '#ffffff',
                      fontSize: 12.5,
                      fontWeight: 600,
                      cursor: 'pointer',
                      border: 'none',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                    }}
                  >
                    <Download size={14} color="#f59e0b" />
                    <span>{isAr ? 'تحميل وطباعة النموذج' : 'Télécharger le Modèle'}</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
