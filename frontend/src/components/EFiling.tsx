import React, { useState } from 'react';
import { 
  FilePlus, 
  Send, 
  Building2, 
  User, 
  FileText, 
  Paperclip, 
  Printer, 
  CheckCircle2, 
  AlertCircle, 
  Eye, 
  ArrowRight,
  ShieldCheck,
  Calendar
} from 'lucide-react';
import { Language, User as UserType } from '../types';
import { api } from '../services/api';
import { RoleBanner } from './RoleBanner';
import { storeAccountRef } from '../utils/session';

interface EFilingProps {
  language: Language;
  user?: UserType | null;
  onOpenAuth?: () => void;
  onNavigateToTracking?: (reference: string) => void;
}

export const EFiling: React.FC<EFilingProps> = ({
  language,
  user = null,
  onOpenAuth,
  onNavigateToTracking,
}) => {
  const isAr = language === 'ar';

  const [courtType, setCourtType] = useState('tpi');
  const [city, setCity] = useState('Casablanca');
  const [caseCategory, setCaseCategory] = useState('commercial');
  
  // Parties
  const [plaintiffName, setPlaintiffName] = useState('Société TECH-SOLUTIONS SARL');
  const [plaintiffId, setPlaintiffId] = useState('RC 458921 - Casablanca');
  const [plaintiffAddress, setPlaintiffAddress] = useState('12, Boulevard Zerktouni, Casablanca');
  
  const [defendantName, setDefendantName] = useState('Société IMMO-NORD SARL');
  const [defendantAddress, setDefendantAddress] = useState('45, Avenue des FAR, Casablanca');
  
  // Claim details
  const [claimSubject, setClaimSubject] = useState(
    isAr 
      ? 'أداء مبالغ كراء تجاري متأخرة وإفراغ المحل للتماطل' 
      : "Paiement d'arriérés de loyers commerciaux et résiliation de bail commercial"
  );
  const [claimFacts, setClaimFacts] = useState(
    isAr
      ? 'حيث يربط العارض بالمدعى عليها عقد كراء تجاري محرر بتاريخ 01/01/2024 بخصوص المحل الكائن بالعنوان أعلاه.\nوحيث توقفت المدعى عليها عن أداء واجبات الكراء من شهر غشت إلى دجنبر 2025 رغم إنذارها بالوفاء طبقاً لمقتضيات القانون 49-16.\nوحيث أصبح التماطل ثابتاً في حقها وفق مقتضيات الفصل 255 من قانون الالتزامات والعقود والمادة 8 من القانون 49-16.'
      : "Attendu qu'un contrat de bail commercial lie la requérante à la société défenderesse depuis le 01/01/2024 concernant le local commercial susmentionné.\nAttendu que la défenderesse a cessé tout paiement des loyers d'août à décembre 2025, totalisant 75.000 MAD, malgré sommation de payer notifiée régulièrement selon la Loi 49-16.\nAttendu que la mise en demeure est demeurée infructueuse après l'expiration du délai légal de 15 jours, rendant le manquement contractuel et la clause résolutoire pleinement effectifs conformément aux dispositions du D.O.C."
  );
  const [requestedAmount, setRequestedAmount] = useState('75000');
  interface Attachment {
    id: string;
    label: string;
    file?: File;
    fileName?: string;
    fileSize?: number;
    filePath?: string;
  }

  const [attachments, setAttachments] = useState<Attachment[]>([
    { id: 'att_1', label: 'Contrat_Bail_Commercial_2024.pdf' },
    { id: 'att_2', label: 'Sommation_Huissier_Notification.pdf' },
    { id: 'att_3', label: 'Relevé_Bancaire_Impayés.pdf' }
  ]);
  const [newAttachmentName, setNewAttachmentName] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [submittedRef, setSubmittedRef] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [attachmentError, setAttachmentError] = useState<string | null>(null);

  const courts = isAr ? [
    { id: 'tpi', name: 'المحكمة الابتدائية' },
    { id: 'commerce', name: 'المحكمة التجارية' },
    { id: 'famille', name: 'قسم قضاء الأسرة' },
    { id: 'social', name: 'المحكمة الابتدائية (غرفة النزاعات الاجتماعية)' },
    { id: 'administratif', name: 'المحكمة الإدارية' },
  ] : [
    { id: 'tpi', name: 'Tribunal de Première Instance' },
    { id: 'commerce', name: 'Tribunal de Commerce' },
    { id: 'famille', name: 'Section de la Famille' },
    { id: 'social', name: 'Chambre des Conflits du Travail' },
    { id: 'administratif', name: 'Tribunal Administratif' },
  ];

  const cities = isAr ? [
    'الدار البيضاء', 'الرباط', 'مراكش', 'فاس', 'طنجة', 'أكادير', 'مكناس', 'وجدة'
  ] : [
    'Casablanca', 'Rabat', 'Marrakech', 'Fès', 'Tanger', 'Agadir', 'Meknès', 'Oujda'
  ];

  const categories = isAr ? [
    { id: 'commercial', name: 'نزاع تجاري / كراء تجاري (قانون 49-16)' },
    { id: 'civil', name: 'نزاع مدني والالتزامات (D.O.C)' },
    { id: 'social', name: 'نزاع شغل وطرد تعسفي (مدونة الشغل)' },
    { id: 'family', name: 'قضايا الأسرة والنفقة والحضانة (مدونة الأسرة)' },
    { id: 'debt', name: 'أمر بالأداء واسترجاع الديون' },
  ] : [
    { id: 'commercial', name: 'Litige commercial & Bail (Loi 49-16)' },
    { id: 'civil', name: 'Droit civil & Obligations (D.O.C)' },
    { id: 'social', name: 'Droit du travail & Licenciement abusif' },
    { id: 'family', name: 'Statut personnel & Pension (Moudawana)' },
    { id: 'debt', name: 'Injonction de payer & Recouvrement' },
  ];

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 o';
    const k = 1024;
    const sizes = ['o', 'Ko', 'Mo', 'Go'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const handleAddAttachment = () => {
    const label = newAttachmentName.trim();
    if (!selectedFile && !label) {
      setAttachmentError(isAr
        ? 'الرجاء اختيار ملف أو إدخال تسمية المستند.'
        : 'Veuillez sélectionner un fichier ou saisir un libellé pour la pièce.');
      return;
    }
    setAttachmentError(null);
    setAttachments([...attachments, {
      id: Date.now().toString(36) + Math.random().toString(36).slice(2),
      label: label || selectedFile?.name || 'Pièce jointe',
      file: selectedFile ?? undefined,
      fileName: selectedFile?.name ?? undefined,
      fileSize: selectedFile?.size ?? undefined,
    }]);
    setNewAttachmentName('');
    setSelectedFile(null);
  };

  const handleRemoveAttachment = (id: string) => {
    setAttachments(attachments.filter((a) => a.id !== id));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);

    if (!user) {
      setSubmitError(
        isAr
          ? 'يرجى تسجيل الدخول أولاً لإيداع طلب مرتبط بحسابك.'
          : 'Veuillez vous connecter pour déposer une requête liée à votre compte.',
      );
      return;
    }

    if (!plaintiffName.trim() || !claimSubject.trim() || !requestedAmount.trim()) {
      const msg = isAr
        ? 'يرجى إكمال الحقول الإلزامية: اسم المدعي، موضوع الدعوى، والمبلغ المطلوب.'
        : 'Veuillez compléter les champs obligatoires : demandeur, objet de la demande et montant réclamé.';
      setSubmitError(msg);
      return;
    }

    const amount = Number(requestedAmount.replace(/[^\d,.-]/g, ''));
    if (!Number.isFinite(amount) || amount <= 0) {
      const msg = isAr
        ? 'المبلغ المطلوب غير صالح. يرجى إدخال مبلغ رقمي أكبر من الصفر.'
        : 'Le montant réclamé est invalide. Veuillez saisir un montant numérique supérieur à zéro.';
      setSubmitError(msg);
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = {
        court_type: courtType,
        city,
        case_category: caseCategory,
        plaintiff_name: plaintiffName,
        plaintiff_id: plaintiffId || undefined,
        plaintiff_address: plaintiffAddress || undefined,
        defendant_name: defendantName,
        defendant_address: defendantAddress || undefined,
        claim_subject: claimSubject,
        claim_facts: claimFacts || undefined,
        requested_amount: amount,
        language,
        attachments: attachments.map((a) => ({
          label: a.label,
          file_name: a.fileName,
          file_size: a.fileSize,
          file_path: a.filePath,
        })),
      };
      const res = await api.submitEFiling(payload);
      setSubmittedRef(res.reference);
      setShowPreview(true);
    } catch (err: any) {
      setSubmitError(err.message || (isAr ? 'فشل تسجيل الطلب. يرجى إعادة المحاولة.' : 'Erreur lors du dépôt de la requête. Veuillez réessayer.'));
    } finally {
      setIsSubmitting(false);
    }
  };


  const handlePrintPetition = () => {
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      window.print();
      return;
    }
    const dir = isAr ? 'rtl' : 'ltr';
    const courtName = courts.find(c => c.id === courtType)?.name || '';
    const dateStr = new Date().toLocaleDateString(isAr ? 'ar-MA' : 'fr-FR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });

    printWindow.document.write(`
      <!DOCTYPE html>
      <html lang="${language}" dir="${dir}">
      <head>
        <meta charset="utf-8" />
        <title>${isAr ? 'مقال افتتاحي للدعوى — المنصة القضائية' : "Requête Introductive d'Instance — E-Filing"}</title>
        <style>
          body {
            font-family: 'Amiri', 'Segoe UI', Tahoma, sans-serif;
            margin: 40px;
            color: #0f172a;
            line-height: 1.8;
            direction: ${dir};
          }
          .header {
            border-bottom: 2px solid #0f172a;
            padding-bottom: 12px;
            margin-bottom: 24px;
            text-align: center;
          }
          .court-title {
            font-size: 18px;
            font-weight: bold;
            color: #0f172a;
            margin-bottom: 4px;
          }
          .box {
            background-color: #f8fafc;
            border: 1px solid #cbd5e1;
            padding: 16px;
            border-radius: 6px;
            margin-bottom: 18px;
          }
          .title {
            font-size: 15px;
            font-weight: bold;
            color: #1e3a8a;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 6px;
            margin-bottom: 10px;
          }
          .facts {
            white-space: pre-wrap;
            font-size: 13.5px;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            padding: 14px;
            border-radius: 4px;
          }
          .footer {
            margin-top: 40px;
            padding-top: 16px;
            border-top: 1px dashed #94a3b8;
            display: flex;
            justify-content: space-between;
            font-size: 12px;
            color: #64748b;
          }
          @media print {
            body { margin: 20px; }
          }
        </style>
      </head>
      <body>
        <div class="header">
          <div style="font-size: 13px; color: #64748b; margin-bottom: 6px;">المملكة المغربية • وزارة العدل • المنظومة القضائية الموحدة</div>
          <div class="court-title">${courtName} بـ${city}</div>
          <div style="font-size: 16px; font-weight: 700; color: #b45309; margin-top: 4px;">
            ${isAr ? 'مقال افتتاحي للدعوى طبقاً للفصلين 31 و32 من قانون المسطرة المدنية' : "Requête Introductive d'Instance (Articles 31 & 32 du CPC)"}
          </div>
          <div style="font-size: 12px; color: #475569; margin-top: 4px;">مرجع الإيداع الإلكتروني: ${submittedRef || 'N/A'} • ${dateStr}</div>
        </div>

        <div class="box">
          <div class="title">${isAr ? 'أولاً: أطراف الخصومة' : 'I. Identification des Parties'}</div>
          <p><strong>${isAr ? 'الطرف المدعي (الطالب):' : 'Partie Requérante :'}</strong> ${plaintiffName} (${plaintiffId}) — ${plaintiffAddress}</p>
          <p><strong>${isAr ? 'الطرف المدعى عليه (المطلوب):' : 'Partie Défenderesse :'}</strong> ${defendantName} — ${defendantAddress}</p>
        </div>

        <div class="box">
          <div class="title">${isAr ? 'ثانياً: موضوع الطلب' : 'II. Objet de la Demande'}</div>
          <p style="font-weight: 600; color: #0f172a;">${claimSubject}</p>
          ${requestedAmount ? `<p style="color: #047857; font-weight: bold;">${isAr ? 'المبلغ المطلوب:' : 'Montant Réclamé :'} ${Number(requestedAmount).toLocaleString()} MAD</p>` : ''}
        </div>

        <div class="box">
          <div class="title">${isAr ? 'ثالثاً: وقائع النزاع والوسائل القانونية' : 'III. Exposé des Faits et Moyens de Droit'}</div>
          <div class="facts">${claimFacts}</div>
        </div>

        <div class="box">
          <div class="title">${isAr ? 'رابعاً: لائحة الوثائق والمستندات المرفقة' : 'IV. Bordereau des Pièces Jointes'}</div>
          <ul>
            ${attachments.map(att => `<li>${att.label}</li>`).join('')}
          </ul>
        </div>

        <div class="footer">
          <div>توقيع الطرف المدعي / الأستاذ(ة) المحامي(ة) بهيئة الدفاع</div>
          <div>وصل إيداع إلكتروني مؤقت صادق لمنصة المستشار</div>
        </div>

        <script>window.onload = function() { window.print(); }</script>
      </body>
      </html>
    `);
    printWindow.document.close();
  };

  return (
    <div style={{ maxWidth: 1080, margin: '24px auto', padding: '0 16px' }}>
      <RoleBanner user={user} language={language} context="efiling" onOpenAuth={onOpenAuth} />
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
              <FilePlus size={26} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                  {isAr ? 'إيداع الطلبات والمقالات القضائية (E-Filing)' : 'Dépôt Électronique de Requêtes (E-Filing)'}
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
                  {isAr ? 'المنظومة القضائية الموحدة' : 'Justice Numérique'}
                </span>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                {isAr
                  ? 'إعداد وتجهيز المقالات الافتتاحية للمحاكم المغربية طبقاً للفصلين 31 و32 من قانون المسطرة المدنية'
                  : "Télé-déclaration et structuration formelle des requêtes selon le Code de Procédure Civile marocain"}
              </p>
          <nav className="procedure-links" aria-label={isAr ? "أقسام الصفحة" : "Sections du parcours"}>
            <a href="#EFiling-juridiction"><span>1</span>{isAr ? "المحكمة" : "Juridiction"}</a>
            <a href="#EFiling-parties"><span>2</span>{isAr ? "الأطراف" : "Parties"}</a>
            <a href="#EFiling-objet"><span>3</span>{isAr ? "الطلب" : "Demande"}</a>
            <a href="#EFiling-pieces"><span>4</span>{isAr ? "الوثائق" : "Pièces"}</a>
          </nav>
            </div>
          </div>

          {submittedRef && (
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              backgroundColor: '#ecfdf5',
              border: '1px solid #a7f3d0',
              padding: '6px 14px',
              borderRadius: 8,
            }}>
              <CheckCircle2 size={16} color="#059669" />
              <span style={{ fontSize: 13, fontWeight: 700, color: '#065f46' }}>
                {submittedRef}
              </span>
            </div>
          )}
        </div>

        {submitError && (
          <div style={{
            backgroundColor: '#fef2f2',
            border: '1px solid #fecaca',
            color: '#991b1b',
            padding: '10px 14px',
            borderRadius: 8,
            fontSize: 13,
            marginBottom: 16,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}>
            <AlertCircle size={18} color="#dc2626" />
            <span>{submitError}</span>
          </div>
        )}
        {/* E-Filing Form */}
        <form onSubmit={handleSubmit}>
          {/* Section 1: Juridiction et Ville */}
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 20,
            marginBottom: 20,
          }}>
            <h3 tabIndex={-1} id="EFiling-juridiction" style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Building2 size={16} color="var(--legal-gold)" />
              <span>{isAr ? '1. المحكمة المختصة والمدينة' : '1. Juridiction Compétente et Ville'}</span>
            </h3>

            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 240px), 1fr))',
              gap: 16,
            }}>
              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'نوع المحكمة' : 'Type de Juridiction'}
                </label>
                <select
                  value={courtType}
                  onChange={(e) => setCourtType(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    backgroundColor: '#ffffff',
                  }}
                >
                  {courts.map(c => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'المدينة / الدائرة القضائية' : 'Ville / Circonscription'}
                </label>
                <select
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    backgroundColor: '#ffffff',
                  }}
                >
                  {cities.map(ct => (
                    <option key={ct} value={ct}>{ct}</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                  {isAr ? 'طبيعة النزاع / المادة القانونية' : 'Matière Juridique'}
                </label>
                <select
                  value={caseCategory}
                  onChange={(e) => setCaseCategory(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    backgroundColor: '#ffffff',
                  }}
                >
                  {categories.map(cat => (
                    <option key={cat.id} value={cat.id}>{cat.name}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* Section 2: Parties */}
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 20,
            marginBottom: 20,
          }}>
            <h3 tabIndex={-1} id="EFiling-parties" style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <User size={16} color="var(--primary-accent)" />
              <span>{isAr ? '2. أطراف الدعوى (المقومات الإلزامية)' : '2. Identification des Parties'}</span>
            </h3>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 320px), 1fr))', gap: 20 }}>
              {/* Demandeur */}
              <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 6, padding: 14 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: '#0369a1', textTransform: 'uppercase' }}>
                  {isAr ? 'الطرف المدعي (الطالب)' : 'Partie Demanderesse (Requérant)'}
                </span>
                <div style={{ marginTop: 8 }}>
                  <input
                    type="text"
                    value={plaintiffName}
                    onChange={(e) => setPlaintiffName(e.target.value)}
                    placeholder={isAr ? 'الاسم الكامل أو اسم الشركة' : 'Nom complet ou raison sociale'}
                    style={{ width: '100%', padding: '7px 10px', fontSize: 12.5, borderRadius: 5, border: '1px solid #cbd5e1', marginBottom: 8 }}
                  />
                  <input
                    type="text"
                    value={plaintiffId}
                    onChange={(e) => setPlaintiffId(e.target.value)}
                    placeholder={isAr ? 'رقم البطاقة الوطنية / السجل التجاري' : 'CIN ou N° Registre de Commerce'}
                    style={{ width: '100%', padding: '7px 10px', fontSize: 12.5, borderRadius: 5, border: '1px solid #cbd5e1', marginBottom: 8 }}
                  />
                  <input
                    type="text"
                    value={plaintiffAddress}
                    onChange={(e) => setPlaintiffAddress(e.target.value)}
                    placeholder={isAr ? 'الموطن / المقر الاجتماعي' : 'Adresse de domicile ou siège'}
                    style={{ width: '100%', padding: '7px 10px', fontSize: 12.5, borderRadius: 5, border: '1px solid #cbd5e1' }}
                  />
                </div>
              </div>

              {/* Défendeur */}
              <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 6, padding: 14 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: '#b91c1c', textTransform: 'uppercase' }}>
                  {isAr ? 'الطرف المدعى عليه (المطلوب)' : 'Partie Défenderesse'}
                </span>
                <div style={{ marginTop: 8 }}>
                  <input
                    type="text"
                    value={defendantName}
                    onChange={(e) => setDefendantName(e.target.value)}
                    placeholder={isAr ? 'الاسم الكامل أو اسم الشركة المطلوبة' : 'Nom ou raison sociale du défendeur'}
                    style={{ width: '100%', padding: '7px 10px', fontSize: 12.5, borderRadius: 5, border: '1px solid #cbd5e1', marginBottom: 8 }}
                  />
                  <input
                    type="text"
                    value={defendantAddress}
                    onChange={(e) => setDefendantAddress(e.target.value)}
                    placeholder={isAr ? 'عنوان التبليغ والاستدعاء' : 'Adresse de notification / siège'}
                    style={{ width: '100%', padding: '7px 10px', fontSize: 12.5, borderRadius: 5, border: '1px solid #cbd5e1' }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Section 3: Faits et Demandes */}
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 20,
            marginBottom: 20,
          }}>
            <h3 tabIndex={-1} id="EFiling-objet" style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <FileText size={16} color="var(--legal-emerald)" />
              <span>{isAr ? '3. موضوع الدعوى والوقائع والطلبات' : '3. Objet de la Demande et Exposé des Faits'}</span>
            </h3>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                {isAr ? 'موضوع المقال القضائي بدقة' : 'Objet précis de la requête'}
              </label>
              <input
                type="text"
                value={claimSubject}
                onChange={(e) => setClaimSubject(e.target.value)}
                style={{
                  width: '100%',
                  padding: '9px 12px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  fontWeight: 600,
                }}
              />
            </div>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                {isAr ? 'عرض الوقائع والوسائل القانونية (المستندات، الفصول المعتمدة)' : 'Exposé sommaire des faits et fondements juridiques'}
              </label>
              <textarea
                value={claimFacts}
                onChange={(e) => setClaimFacts(e.target.value)}
                rows={5}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  lineHeight: 1.6,
                }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 6, color: '#334155' }}>
                {isAr ? 'المبلغ المطلوب أو قيمة الدعوى (درهم مغربي)' : 'Montant principal réclamé (MAD)'}
              </label>
              <input
                type="number"
                value={requestedAmount}
                onChange={(e) => setRequestedAmount(e.target.value)}
                style={{
                  width: '260px',
                  padding: '8px 12px',
                  borderRadius: 6,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  fontWeight: 700,
                  color: 'var(--legal-emerald)',
                }}
              />
            </div>
          </div>

          {/* Section 4: Pièces jointes */}
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 20,
            marginBottom: 24,
          }}>
            <h3 tabIndex={-1} id="EFiling-pieces" style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Paperclip size={16} color="var(--primary-accent)" />
              <span>{isAr ? '4. الوثائق والمستندات المدلى بها (Bordereau des pièces)' : '4. Bordereau des Pièces Jointes'}</span>
            </h3>

            <div style={{ display: 'flex', gap: 8, marginBottom: 10, flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.webp"
                onChange={(e) => {
                  const file = e.target.files?.[0] ?? null;
                  setSelectedFile(file);
                  if (file && !newAttachmentName.trim()) {
                    setNewAttachmentName(file.name);
                  }
                }}
                style={{ padding: '6px 10px', fontSize: 12.5, borderRadius: 6, border: '1px solid #cbd5e1', backgroundColor: '#ffffff' }}
              />
              <input
                type="text"
                value={newAttachmentName}
                onChange={(e) => setNewAttachmentName(e.target.value)}
                placeholder={isAr ? 'تعديل تسمية المستند...' : 'Ajuster le libellé de la pièce...'}
                style={{ flex: 1, minWidth: 220, padding: '7px 12px', fontSize: 12.5, borderRadius: 6, border: '1px solid #cbd5e1' }}
              />
              <button
                type="button"
                onClick={handleAddAttachment}
                disabled={!selectedFile && !newAttachmentName.trim()}
                style={{
                  backgroundColor: (!selectedFile && !newAttachmentName.trim()) ? '#e2e8f0' : '#ffffff',
                  border: '1px solid #cbd5e1',
                  borderRadius: 6,
                  padding: '7px 14px',
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: (!selectedFile && !newAttachmentName.trim()) ? 'not-allowed' : 'pointer',
                  color: 'var(--primary-navy)',
                  opacity: (!selectedFile && !newAttachmentName.trim()) ? 0.5 : 1,
                }}
              >
                {isAr ? '+ إضافة وثيقة' : '+ Ajouter la pièce'}
              </button>
            </div>

            {attachmentError && (
              <div style={{
                backgroundColor: '#fef2f2',
                border: '1px solid #fecaca',
                color: '#991b1b',
                padding: '8px 12px',
                borderRadius: 6,
                fontSize: 13,
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                marginBottom: 10,
              }}>
                <AlertCircle size={16} color="#dc2626" />
                <span>{attachmentError}</span>
              </div>
            )}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {attachments.map((att) => (
                <div key={att.id} style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  backgroundColor: '#ffffff',
                  border: '1px solid #e2e8f0',
                  padding: '6px 12px',
                  borderRadius: 6,
                  fontSize: 12.5,
                }}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Paperclip size={13} color="#64748b" />
                    <span>{att.label}</span>
                    {att.fileName && (
                      <span style={{ fontSize: 11, color: '#64748b', marginLeft: 6 }}>
                        ({att.fileName} • {formatFileSize(att.fileSize ?? 0)})
                      </span>
                    )}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRemoveAttachment(att.id)}
                    style={{ color: '#ef4444', fontSize: 11, cursor: 'pointer', border: 'none', background: 'transparent' }}
                  >
                    {isAr ? 'حذف' : 'Supprimer'}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Action Submit */}
          <div style={{ display: 'flex', justifyContent: 'center', gap: 14, flexWrap: 'wrap' }}>
            <button
              type="submit"
              disabled={isSubmitting}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                backgroundColor: 'var(--primary-navy)',
                color: '#ffffff',
                padding: '12px 28px',
                borderRadius: 8,
                fontSize: 14,
                fontWeight: 700,
                boxShadow: '0 4px 12px rgba(15,23,42,0.15)',
                cursor: isSubmitting ? 'not-allowed' : 'pointer',
                opacity: isSubmitting ? 0.6 : 1,
              }}
            >
              {isSubmitting ? (
                <>
                  <span style={{ fontSize: 14, fontWeight: 700 }}>{isAr ? 'جاري الإيداع…' : 'Enregistrement en cours…'}</span>
                </>
              ) : (
                <>
                  <Send size={16} color="var(--legal-gold)" />
              <span>{isAr ? 'تسجيل الطلب وتوليد المقال القضائي' : 'Valider & Générer la Requête Officielle'}</span>
                </>
              )}
            </button>

            {submittedRef && (
              <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap' }}>
                <button
                type="button"
                onClick={handlePrintPetition}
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
                <Printer size={16} color="var(--primary-accent)" />
                <span>{isAr ? 'تحميل / طباعة المقال (PDF)' : 'Télécharger la Requête (PDF)'}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  if (submittedRef) {
                    storeAccountRef('efiling', user?.user_id, submittedRef);
                  }
                  onNavigateToTracking?.(submittedRef || '');
                }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  backgroundColor: '#f8fafc',
                  border: '1px solid #cbd5e1',
                  color: 'var(--primary-navy)',
                  padding: '12px 22px',
                  borderRadius: 8,
                  fontSize: 14,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <ArrowRight size={16} color="var(--primary-accent)" />
                <span>{isAr ? 'انتقال إلى متابعة الملف' : 'Accéder au suivi du dossier'}</span>
              </button>
              </div>
            )}
          </div>
        </form>

        {/* Structured Preview */}
        {showPreview && submittedRef && (
          <div className="animate-fade-in" style={{
            marginTop: 28,
            borderTop: '2px solid var(--border-subtle)',
            paddingTop: 24,
          }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: 16,
              flexWrap: 'wrap',
              gap: 10,
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary-navy)', display: 'flex', alignItems: 'center', gap: 8 }}>
                <Eye size={18} color="var(--legal-emerald)" />
                <span>{isAr ? 'معاينة المقال الافتتاحي المولد رسمياً' : "Aperçu Formel de la Requête d'Instance"}</span>
              </h3>
              <button
                onClick={handlePrintPetition}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  padding: '6px 14px',
                  borderRadius: 6,
                  backgroundColor: '#f1f5f9',
                  border: '1px solid #cbd5e1',
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: 'pointer',
                  color: 'var(--primary-navy)',
                }}
              >
                <Printer size={14} />
                <span>{isAr ? 'طباعة المقال PDF' : 'Imprimer en PDF'}</span>
              </button>
            </div>

            <div style={{
              backgroundColor: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: 8,
              padding: 24,
              fontSize: 13.5,
              lineHeight: 1.8,
            }}>
              <div style={{ textAlign: 'center', marginBottom: 16, borderBottom: '1px dashed #cbd5e1', paddingBottom: 12 }}>
                <p style={{ fontWeight: 800, fontSize: 16, color: '#0f172a', margin: 0 }}>
                  {isAr ? `إلى السيد رئيس ${courts.find(c => c.id === courtType)?.name} بـ${city}` : `À Monsieur le Président du ${courts.find(c => c.id === courtType)?.name} de ${city}`}
                </p>
                <p style={{ fontSize: 12, color: '#64748b', margin: '4px 0 0' }}>
                  {isAr ? `مرجع التسجيل الإلكتروني: ${submittedRef}` : `Référence E-Filing: ${submittedRef}`}
                </p>
              </div>

              <p><strong>{isAr ? 'المدعي (الطالب):' : 'Demandeur :'}</strong> {plaintiffName} ({plaintiffId}), {plaintiffAddress}</p>
              <p><strong>{isAr ? 'المدعى عليه (المطلوب):' : 'Défendeur :'}</strong> {defendantName}, {defendantAddress}</p>
              <p><strong>{isAr ? 'موضوع الدعوى:' : 'Objet :'}</strong> {claimSubject}</p>
              {requestedAmount && (
                <p><strong>{isAr ? 'قيمة الطلب:' : 'Montant Réclamé :'}</strong> <span style={{ color: '#047857', fontWeight: 700 }}>{Number(requestedAmount).toLocaleString()} MAD</span></p>
              )}

              <div style={{ marginTop: 14 }}>
                <div style={{ fontWeight: 700, color: '#1e3a8a', marginBottom: 4 }}>
                  {isAr ? 'عرض الوقائع والأسانيد:' : 'Exposé des Faits et Moyens :'}
                </div>
                <div style={{ whiteSpace: 'pre-wrap', background: '#ffffff', padding: 12, borderRadius: 6, border: '1px solid #e2e8f0' }}>
                  {claimFacts}
                </div>
              </div>

              <div style={{ marginTop: 14 }}>
                <div style={{ fontWeight: 700, color: '#1e3a8a', marginBottom: 4 }}>
                  {isAr ? 'المستندات المؤيدة للطلب:' : 'Pièces Déposées au Greffe :'}
                </div>
                <ul style={{ margin: 0, paddingLeft: isAr ? 0 : 20, paddingRight: isAr ? 20 : 0 }}>
                  {attachments.map((a) => <li key={a.id}>{a.label}</li>)}
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
