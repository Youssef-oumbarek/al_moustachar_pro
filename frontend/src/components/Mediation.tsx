import React, { useState } from 'react';
import { 
  Handshake, 
  Users, 
  FileCheck, 
  Send, 
  Printer, 
  CheckCircle2, 
  Building2, 
  Phone, 
  Mail, 
  Scale, 
  AlertCircle,
  FileText,
  BadgePercent,
  Calendar,
  ArrowRight,
  Loader2
} from 'lucide-react';
import { Language, User } from '../types';
import { api } from '../services/api';
import { RoleBanner } from './RoleBanner';
import { storeAccountRef } from '../utils/session';
import { demoEnabled } from '../demo';

interface MediationProps {
  language: Language;
  user?: User | null;
  onOpenAuth?: () => void;
  onNavigateToCase?: (caseId: string) => void;
}

interface Mediator {
  id: string;
  name: string;
  institution: string;
  city: string;
  specialty: string;
  phone: string;
  email: string;
  casesResolved: number;
}

export const Mediation: React.FC<MediationProps> = ({
  language,
  user = null,
  onOpenAuth,
  onNavigateToCase,
}) => {
  const isAr = language === 'ar';

  const mediators: Mediator[] = demoEnabled ? [
    {
      id: 'med_1',
      name: isAr ? 'الأستاذ عبد الرحيم القادري' : 'Me Abderrahim El Kadiri',
      institution: isAr ? 'مركز الدار البيضاء للتحكيم والوساطة (CIMAC)' : 'Centre International de Médiation et d’Arbitrage de Casablanca (CIMAC)',
      city: isAr ? 'الدار البيضاء' : 'Casablanca',
      specialty: isAr ? 'منازعات التجارة، الشركات والكراء التجاري (قانون 49-16)' : 'Contentieux commercial, baux commerciaux & droit des affaires',
      phone: '+212 5 22 87 65 43',
      email: 'a.elkadiri@cimac.ma',
      casesResolved: 84,
    },
    {
      id: 'med_2',
      name: isAr ? 'الدكتورة ليلى بنونة' : 'Dr. Leïla Benouna',
      institution: isAr ? 'هيئة الوساطة والصلح التوافقي بالرباط' : 'Centre de Médiation et de Conciliation de Rabat',
      city: isAr ? 'الرباط' : 'Rabat',
      specialty: isAr ? 'نزاعات الشغل الفردية والجماعية والمسؤولية المدنية' : 'Conflits du travail, relations professionnelles & D.O.C',
      phone: '+212 5 37 66 12 90',
      email: 'l.benouna@mediation-rabat.ma',
      casesResolved: 112,
    },
    {
      id: 'med_3',
      name: isAr ? 'الأستاذ حكيم المنصوري' : 'Me Hakim Mansouri',
      institution: isAr ? 'غرفة الوساطة الأسرية والتركات بمراكش' : 'Chambre de Médiation Familiale et Successorale de Marrakech',
      city: isAr ? 'مراكش' : 'Marrakech',
      specialty: isAr ? 'قسمة التركات الرضائية، التركات الشائكة والصلح الأسري' : 'Partage amiable des successions, Moudawana & indivision',
      phone: '+212 5 24 33 88 11',
      email: 'h.mansouri@marrakech-mediation.ma',
      casesResolved: 95,
    },
  ] : [{
    id: 'pending',
    name: isAr ? 'لم يعيّن وسيط بعد' : 'Médiateur à désigner',
    institution: '',
    city: '',
    specialty: '',
    phone: '',
    email: '',
    casesResolved: 0,
  }];

  // Submission Form State
  const [applicantName, setApplicantName] = useState('Société TECH-SOLUTIONS SARL');
  const [respondentName, setRespondentName] = useState('Société IMMO-NORD SARL');
  const [selectedMediatorId, setSelectedMediatorId] = useState(mediators[0].id);
  const [disputeCategory, setDisputeCategory] = useState('commercial');
  const [disputeSummary, setDisputeSummary] = useState(
    isAr
      ? 'نزاع حول أداء متأخرات كراء تجاري بقيمة 75.000 درهم ورغبة الطرفين في الوصول إلى جدول أداء توافقي وتفادي فسخ العقد والإفراغ القضائي.'
      : 'Différend concernant le règlement de 75.000 MAD d’arriérés locatifs commerciaux. Souhait mutuel d’établir un échéancier d’apurement amiable pour préserver le bail sans recours contentieux.'
  );
  const [proposedCompromise, setProposedCompromise] = useState(
    isAr
      ? '1. أداء دفعة فورية قدرها 25.000 درهم عند توقيع محضر الصلح.\n2. أداء الباقي (50.000 درهم) على 5 أقساط شهرية متساوية بمعدل 10.000 درهم شهرياً.\n3. تنازل المكري عن مسطرة الإفراغ مقابل الالتزام الدقيق بجدول الوفاء.'
      : '1. Versement immédiat de 25.000 MAD à la signature du procès-verbal de conciliation.\n2. Règlement du solde (50.000 MAD) en 5 mensualités consécutives de 10.000 MAD.\n3. Désistement réciproque de toute action résolutoire ou réclamation d’astreinte.'
  );

  const [settlementAmount, setSettlementAmount] = useState('75000');
  const [paymentSchedule, setPaymentSchedule] = useState(
    isAr
      ? '25.000 درهم عند التوقيع، ثم 5 أقساط شهرية متساوية بقيمة 10.000 درهم.'
      : '25.000 MAD à la signature, puis 5 mensualités de 10.000 MAD.'
  );

  const [submittedMediationRef, setSubmittedMediationRef] = useState<string | null>(null);
  const [savedStatus, setSavedStatus] = useState<string | null>(null);
  const [showPvPreview, setShowPvPreview] = useState(false);
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const formatMediationStatus = (value: string) => {
    if (value === "Accord signé / En attente d'homologation") {
      return isAr ? 'اتفاق موقّع / في انتظار المصادقة' : value;
    }
    if (value === 'Homologué') {
      return isAr ? 'مصادق عليه' : value;
    }
    if (value === 'Rejeté') {
      return isAr ? 'مرفوض' : value;
    }
    return value;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return;

    setSubmitError(null);

    if (!user) {
      setSubmitError(
        isAr
          ? 'يرجى تسجيل الدخول أولاً لتسجيل محضر صلح مرتبط بحسابك.'
          : 'Veuillez vous connecter pour enregistrer un accord de médiation lié à votre compte.',
      );
      return;
    }

    const chosenMediator = mediators.find((m) => m.id === selectedMediatorId) || mediators[0];
    const parsedAmount = Number(settlementAmount);

    setSaving(true);
    try {
      const res = await api.createMediation({
        mediator_name: chosenMediator.name,
        mediator_institution: chosenMediator.institution,
        party_one_name: applicantName.trim(),
        party_two_name: respondentName.trim(),
        dispute_category: disputeCategory,
        dispute_subject: disputeSummary.trim(),
        mutual_concessions: proposedCompromise.trim(),
        amount: settlementAmount.trim() && Number.isFinite(parsedAmount) ? parsedAmount : undefined,
        payment_schedule: paymentSchedule.trim() || undefined,
        language,
        status: "Accord signé / En attente d'homologation",
      });
      setSubmittedMediationRef(res.reference);
      setSavedStatus(res.status);
      setShowPvPreview(true);
    } catch {
      setSubmitError(
        isAr
          ? 'تعذر تسجيل محضر الصلح. يرجى المحاولة مرة أخرى.'
          : "Impossible d'enregistrer le procès-verbal de médiation. Veuillez réessayer."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleOpenTracking = () => {
    if (submittedMediationRef) {
      storeAccountRef('mediation', user?.user_id, submittedMediationRef);
    }
    onNavigateToCase?.(submittedMediationRef || '');
  };

  const handlePrintPV = () => {
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      window.print();
      return;
    }
    const dir = isAr ? 'rtl' : 'ltr';
    const chosenMediator = mediators.find(m => m.id === selectedMediatorId) || mediators[0];
    const dateStr = new Date().toLocaleDateString(isAr ? 'ar-MA' : 'fr-FR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
    const parsedAmount = Number(settlementAmount);
    const formattedAmount = settlementAmount.trim() && Number.isFinite(parsedAmount)
      ? `${parsedAmount.toLocaleString(isAr ? 'ar-MA' : 'fr-FR')} MAD`
      : '';

    printWindow.document.write(`
      <!DOCTYPE html>
      <html lang="${language}" dir="${dir}">
      <head>
        <meta charset="utf-8" />
        <title>${isAr ? 'محضر اتفاق صلح ووساطة اتفاقية — القانون 95-17' : 'Procès-Verbal de Conciliation & Transaction — Loi 95-17'}</title>
        <style>
          body {
            font-family: 'Amiri', 'Segoe UI', Tahoma, sans-serif;
            margin: 40px;
            color: #0f172a;
            line-height: 1.8;
            direction: ${dir};
          }
          .header {
            text-align: center;
            border-bottom: 2px solid #0f172a;
            padding-bottom: 16px;
            margin-bottom: 24px;
          }
          .title {
            font-size: 20px;
            font-weight: bold;
            color: #0f172a;
            margin: 4px 0;
          }
          .law-ref {
            font-size: 13px;
            color: #b45309;
            font-weight: bold;
          }
          .box {
            background-color: #f8fafc;
            border: 1px solid #cbd5e1;
            padding: 18px;
            border-radius: 6px;
            margin-bottom: 20px;
          }
          .box-title {
            font-size: 15px;
            font-weight: bold;
            color: #1e3a8a;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 6px;
            margin-bottom: 12px;
          }
          .content {
            white-space: pre-wrap;
            font-size: 14px;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            padding: 16px;
            border-radius: 4px;
          }
          .signatures {
            margin-top: 50px;
            display: flex;
            justify-content: space-between;
            text-align: center;
            font-size: 13px;
            font-weight: bold;
          }
          .sig-box {
            width: 30%;
            border-top: 1px solid #94a3b8;
            padding-top: 10px;
          }
          @media print {
            body { margin: 20px; }
          }
        </style>
      </head>
      <body>
        <div class="header">
          <div style="font-size: 13px; color: #64748b;">المملكة المغربية • المنظومة القضائية الموحدة للوساطة والتحكيم</div>
          <div class="title">${isAr ? 'محضر اتفاق صلح وتراضٍ (وساطة اتفاقية)' : 'Procès-Verbal d’Accord Transactionnel & Conciliation'}</div>
          <div class="law-ref">${isAr ? 'محرر وفق مقتضيات القانون رقم 95-17 والفصل 1098 من قانون الالتزامات والعقود المغربي' : 'Rédigé conformément à la Loi n° 95-17 et aux articles 1098 et suivants du D.O.C marocain'}</div>
          <div style="font-size: 12px; color: #475569; margin-top: 6px;">مرجع الوساطة: ${submittedMediationRef || 'N/A'} • ${dateStr}</div>
        </div>

        <div class="box">
          <div class="box-title">${isAr ? 'أولاً: أطراف الاتفاق' : 'I. Parties à la Transaction'}</div>
          <p><strong>${isAr ? 'الطرف الأول:' : 'Première Partie :'}</strong> ${applicantName}</p>
          <p><strong>${isAr ? 'الطرف الثاني:' : 'Seconde Partie :'}</strong> ${respondentName}</p>
          <p><strong>${isAr ? 'السيد(ة) الوسيط(ة) المعين:' : 'Médiateur Désigné :'}</strong> ${chosenMediator.name} (${chosenMediator.institution})</p>
        </div>

        <div class="box">
          <div class="box-title">${isAr ? 'ثانياً: موضوع النزاع المطروح' : 'II. Objet du Différend'}</div>
          <div class="content">${disputeSummary}</div>
        </div>

        <div class="box">
          <div class="box-title">${isAr ? 'ثالثاً: بنود الاتفاق والالتزامات المتبادلة (قوة الشيء المقضي به)' : 'III. Clauses de l’Accord & Engagements Réciproques'}</div>
          <div class="content">${proposedCompromise}</div>
          ${formattedAmount ? `<p><strong>${isAr ? 'المبلغ الإجمالي للاتفاق:' : 'Montant global de l’accord :'}</strong> ${formattedAmount}</p>` : ''}
          ${paymentSchedule.trim() ? `<p><strong>${isAr ? 'جدول الأداء:' : 'Échéancier de paiement :'}</strong> ${paymentSchedule}</p>` : ''}
          <p style="font-size: 12px; color: #047857; margin-top: 10px; font-weight: bold;">
            ${isAr 
              ? 'ملاحظة قانونية: يكتسي هذا الاتفاق حجية الشيء المقضي به بين طرفيه بمجرد تذييله بالصيغة التنفيذية طبقاً للمادة 85 من القانون 95-17.'
              : 'Effet juridique : Cet accord a entre les parties l’autorité de la chose jugée et devient exécutoire dès homologation judiciaire (Art. 85 Loi 95-17).'}
          </p>
        </div>

        <div class="signatures">
          <div class="sig-box">${isAr ? 'توقيع الطرف الأول' : 'Signature Partie 1'}<br/><br/>${applicantName}</div>
          <div class="sig-box">${isAr ? 'توقيع الوسيط الاتفاقي' : 'Le Médiateur Agréé'}<br/><br/>${chosenMediator.name}</div>
          <div class="sig-box">${isAr ? 'توقيع الطرف الثاني' : 'Signature Partie 2'}<br/><br/>${respondentName}</div>
        </div>

        <script>window.onload = function() { window.print(); }</script>
      </body>
      </html>
    `);
    printWindow.document.close();
  };

  return (
    <div style={{ maxWidth: 1080, margin: '24px auto', padding: '0 16px' }}>
      <RoleBanner user={user} language={language} context="mediation" onOpenAuth={onOpenAuth} />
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
              backgroundColor: '#ecfdf5',
              color: '#059669',
              padding: 10,
              borderRadius: 8,
              border: '1px solid #a7f3d0',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              <Handshake size={26} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                  {isAr ? 'الوساطة والتحكيم والتسوية الودية' : 'Médiation, Arbitrage & Règlement Amiable'}
                </h2>
                <span style={{
                  backgroundColor: '#ecfdf5',
                  color: '#047857',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: 12,
                  border: '1px solid #6ee7b7',
                }}>
                  {isAr ? 'القانون 95-17' : 'Loi n° 95-17'}
                </span>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                {isAr
                  ? 'حل النزاعات ودياً عبر وسطاء معتمدين وصياغة محاضر صلح ذات قوة تنفيذية طبقاً للتشريع المغربي'
                  : 'Résolution amiable des litiges commerciaux, sociaux et successoraux avec homologation exécutoire'}
              </p>
          <nav className="procedure-links" aria-label={isAr ? "أقسام الصفحة" : "Sections du parcours"}>
            <a href="#Mediation-mediateur"><span>1</span>{isAr ? "الوسيط" : "Médiateur"}</a>
            <a href="#Mediation-accord"><span>2</span>{isAr ? "الاتفاق" : "Accord"}</a>
          </nav>
            </div>
          </div>

          {submittedMediationRef && (
            <div style={{
              backgroundColor: '#ecfdf5',
              border: '1px solid #a7f3d0',
              padding: '8px 14px',
              borderRadius: 8,
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              flexWrap: 'wrap',
            }}>
              <CheckCircle2 size={16} color="#059669" />
              <span style={{ fontSize: 13, fontWeight: 700, color: '#065f46' }}>
                {submittedMediationRef}
              </span>
              {savedStatus && (
                <span style={{ fontSize: 11.5, fontWeight: 600, color: '#047857' }}>
                  • {formatMediationStatus(savedStatus)}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Section 1: Certified Mediators Directory */}
        <div style={{ marginBottom: 28 }}>
          <h3 tabIndex={-1} id="Mediation-mediateur" style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Users size={18} color="var(--legal-gold)" />
            <span>{isAr ? '1. دليل الوسطاء والمحكمين المعتمدين بالمملكة' : '1. Médiateurs et Arbitres Agréés (Annuaire Officiel)'}</span>
          </h3>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))',
            gap: 16,
          }}>
            {mediators.map((m) => {
              const isSelected = selectedMediatorId === m.id;
              return (
                <div
                  key={m.id}
                  onClick={() => setSelectedMediatorId(m.id)}
                  style={{
                    backgroundColor: isSelected ? '#f0fdf4' : '#f8fafc',
                    border: isSelected ? '2px solid #059669' : '1px solid #e2e8f0',
                    borderRadius: 8,
                    padding: 16,
                    cursor: 'pointer',
                    transition: 'all 0.2s',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
                    <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                      {m.name}
                    </h4>
                    <span style={{ fontSize: 11, backgroundColor: '#dcfce7', color: '#166534', padding: '2px 8px', borderRadius: 10, fontWeight: 600 }}>
                      {m.city}
                    </span>
                  </div>

                  <p style={{ fontSize: 11.5, color: '#64748b', margin: '0 0 8px', fontWeight: 500 }}>
                    {m.institution}
                  </p>

                  <p style={{ fontSize: 12, color: '#334155', margin: '0 0 10px', lineHeight: 1.4 }}>
                    <strong>{isAr ? 'المجال:' : 'Spécialité :'}</strong> {m.specialty}
                  </p>

                  <div style={{ fontSize: 11.5, color: '#0369a1', display: 'flex', flexDirection: 'column', gap: 3, borderTop: '1px dashed #cbd5e1', paddingTop: 8 }}>
                    <div>{m.phone} • {m.email}</div>
                    <div style={{ color: '#059669', fontWeight: 600 }}>
                      ✓ {m.casesResolved} {isAr ? 'ملف صلح تم تسويته بنجاح' : 'dossiers conciliés avec succès'}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Section 2: Mediation Application Form */}
        <form onSubmit={handleSubmit}>
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 20,
            marginBottom: 24,
          }}>
            <h3 tabIndex={-1} id="Mediation-accord" style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Scale size={18} color="var(--primary-accent)" />
              <span>{isAr ? '2. طلب فتح مسطرة الوساطة الاتفاقية' : '2. Demande d’Ouverture de Médiation Conventionnelle'}</span>
            </h3>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))', gap: 16, marginBottom: 16 }}>
              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'الطرف طالب الوساطة' : 'Partie Demanderesse'}
                </label>
                <input
                  type="text"
                  value={applicantName}
                  onChange={(e) => setApplicantName(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'الطرف المطلوب للصلح' : 'Partie Adverse'}
                </label>
                <input
                  type="text"
                  value={respondentName}
                  onChange={(e) => setRespondentName(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1' }}
                />
              </div>
            </div>

            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                {isAr ? 'ملخص النزاع والنقاط الخلافية' : 'Exposé synthétique du litige'}
              </label>
              <textarea
                value={disputeSummary}
                onChange={(e) => setDisputeSummary(e.target.value)}
                rows={3}
                style={{ width: '100%', padding: '10px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1', lineHeight: 1.5 }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                {isAr ? 'مشروع بنود الاتفاق والتسوية المقترحة (الالتزامات المتبادلة)' : 'Projet de protocole transactionnel et concessions mutuelles'}
              </label>
              <textarea
                value={proposedCompromise}
                onChange={(e) => setProposedCompromise(e.target.value)}
                rows={4}
                style={{ width: '100%', padding: '10px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1', lineHeight: 1.5 }}
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))', gap: 16, marginTop: 16 }}>
              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'المبلغ الإجمالي للاتفاق (درهم)' : "Montant global de l'accord (MAD)"}
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={settlementAmount}
                  onChange={(e) => setSettlementAmount(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'جدول الأداء ومواعيده' : 'Échéancier et modalités de paiement'}
                </label>
                <input
                  type="text"
                  value={paymentSchedule}
                  onChange={(e) => setPaymentSchedule(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', fontSize: 13, borderRadius: 6, border: '1px solid #cbd5e1' }}
                />
              </div>
            </div>
          </div>

          {submitError && (
            <div role="alert" style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              backgroundColor: '#fef2f2',
              border: '1px solid #fecaca',
              color: '#991b1b',
              borderRadius: 8,
              padding: '12px 16px',
              marginBottom: 16,
              fontSize: 13,
              fontWeight: 600,
            }}>
              <AlertCircle size={16} />
              <span>{submitError}</span>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'center', gap: 14, flexWrap: 'wrap' }}>
            <button
              type="submit"
              disabled={saving}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                backgroundColor: '#059669',
                color: '#ffffff',
                padding: '12px 28px',
                borderRadius: 8,
                fontSize: 14,
                fontWeight: 700,
                cursor: saving ? 'wait' : 'pointer',
                border: 'none',
                opacity: saving ? 0.75 : 1,
                boxShadow: '0 4px 12px rgba(5, 150, 105, 0.2)',
              }}
            >
              {saving ? <Loader2 className="animate-spin" size={16} /> : <Send size={16} />}
              <span>
                {saving
                  ? (isAr ? 'جاري تسجيل المحضر…' : 'Enregistrement du procès-verbal…')
                  : (isAr ? 'إيداع طلب الوساطة وتوليد محضر الصلح' : 'Générer le Procès-Verbal de Conciliation')}
              </span>
            </button>

            {submittedMediationRef && (
              <button
                type="button"
                onClick={handlePrintPV}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  backgroundColor: '#ffffff',
                  border: '1px solid #cbd5e1',
                  color: 'var(--primary-navy)',
                  padding: '12px 22px',
                  borderRadius: 8,
                  fontSize: 14,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <Printer size={16} color="#059669" />
                <span>{isAr ? 'طباعة محضر اتفاق الصلح (PDF)' : 'Imprimer le Procès-Verbal (PDF)'}</span>
              </button>
            )}

            {submittedMediationRef && onNavigateToCase && (
              <button
                type="button"
                onClick={handleOpenTracking}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  backgroundColor: 'var(--primary-navy)',
                  border: '1px solid var(--primary-navy)',
                  color: '#ffffff',
                  padding: '12px 22px',
                  borderRadius: 8,
                  fontSize: 14,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <ArrowRight size={16} color="var(--legal-gold)" />
                <span>{isAr ? 'تتبع الملف في المحكمة' : 'Suivre le dossier'}</span>
              </button>
            )}
          </div>
        </form>

        {/* Preview of PV */}
        {showPvPreview && submittedMediationRef && (
          <div className="animate-fade-in" style={{
            marginTop: 32,
            borderTop: '2px solid var(--border-subtle)',
            paddingTop: 24,
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary-navy)', display: 'flex', alignItems: 'center', gap: 8 }}>
                <FileCheck size={18} color="#059669" />
                <span>{isAr ? 'نموذج محضر اتفاق صلح رسمي (قابل للتبليغ والتنفيذ)' : 'Procès-Verbal d’Accord Transactionnel Homologable'}</span>
              </h3>
              <button
                type="button"
                onClick={handlePrintPV}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  padding: '6px 14px',
                  borderRadius: 6,
                  backgroundColor: '#f0fdf4',
                  border: '1px solid #86efac',
                  color: '#15803d',
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <Printer size={14} />
                <span>{isAr ? 'طباعة كملف PDF' : 'Enregistrer en PDF'}</span>
              </button>
            </div>

            <div style={{
              backgroundColor: '#f8fafc',
              border: '1px solid #cbd5e1',
              borderRadius: 8,
              padding: 24,
              fontSize: 13.5,
              lineHeight: 1.8,
            }}>
              <div style={{ textAlign: 'center', borderBottom: '1px dashed #cbd5e1', paddingBottom: 14, marginBottom: 16 }}>
                <div style={{ fontSize: 16, fontWeight: 800, color: '#0f172a' }}>
                  {isAr ? 'محضر اتفاق صلح وتراضٍ ملزم للأطراف' : 'Protocole d’Accord Transactionnel & Conciliation'}
                </div>
                <div style={{ fontSize: 12, color: '#b45309', fontWeight: 600, marginTop: 4 }}>
                  {isAr ? `المرجع: ${submittedMediationRef} • تحت إشراف: ${mediators.find(m => m.id === selectedMediatorId)?.name}` : `Réf : ${submittedMediationRef} • Sous l’égide de : ${mediators.find(m => m.id === selectedMediatorId)?.name}`}
                </div>
                {savedStatus && (
                  <div style={{ fontSize: 11.5, color: '#047857', fontWeight: 600, marginTop: 2 }}>
                    {formatMediationStatus(savedStatus)}
                  </div>
                )}
              </div>

              <p><strong>{isAr ? 'الطرف الأول:' : 'Partie 1 :'}</strong> {applicantName}</p>
              <p><strong>{isAr ? 'الطرف الثاني:' : 'Partie 2 :'}</strong> {respondentName}</p>
              
              <div style={{ marginTop: 14 }}>
                <div style={{ fontWeight: 700, color: '#1e3a8a' }}>{isAr ? 'موضوع الصلح والتنازلات المتبادلة:' : 'Concessions Mutuelles et Règlements :'}</div>
                <div style={{ whiteSpace: 'pre-wrap', background: '#fff', border: '1px solid #e2e8f0', borderRadius: 6, padding: 12, marginTop: 6 }}>
                  {proposedCompromise}
                </div>
              </div>

              {(settlementAmount.trim() || paymentSchedule.trim()) && (
                <div style={{ marginTop: 12, background: '#fff', border: '1px solid #e2e8f0', borderRadius: 6, padding: 12, fontSize: 12.5 }}>
                  {settlementAmount.trim() && (
                    <div>
                      <strong>{isAr ? 'المبلغ الإجمالي:' : 'Montant global :'}</strong>{' '}
                      {Number.isFinite(Number(settlementAmount))
                        ? `${Number(settlementAmount).toLocaleString(isAr ? 'ar-MA' : 'fr-FR')} MAD`
                        : settlementAmount}
                    </div>
                  )}
                  {paymentSchedule.trim() && (
                    <div style={{ marginTop: 4 }}>
                      <strong>{isAr ? 'جدول الأداء:' : 'Échéancier :'}</strong> {paymentSchedule}
                    </div>
                  )}
                </div>
              )}

              <div style={{ marginTop: 14, fontSize: 12, color: '#047857', fontWeight: 600 }}>
                {isAr
                  ? 'يصرح الطرفان بأن هذا الاتفاق نهائي وبات ولا يجوز الرجوع فيه أو الطعن فيه، ويخضع لمسطرة التذييل بالصيغة التنفيذية وفقاً للقانون 95-17.'
                  : 'Les parties déclarent que cette transaction éteint définitivement le litige et s’engagent à la soumettre au président du tribunal pour ordonnance d’homologation exécutoire.'}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
