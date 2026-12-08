import React, { useState, useEffect } from 'react';
import { 
  FolderSearch, 
  Search, 
  Clock, 
  CheckCircle2, 
  AlertCircle, 
  UserCheck, 
  Building2, 
  Calendar, 
  Gavel, 
  Phone, 
  Mail, 
  ExternalLink,
  ChevronRight,
  Shield,
  FileText,
  Handshake
} from 'lucide-react';
import { Language, MediationListItem, MediationRecord, User } from '../types';
import { api } from '../services/api';
import { RoleBanner } from './RoleBanner';
import { canManageDossiers, isAdminRole } from '../utils/roles';
import { demoEnabled } from '../demo';
import { consumeAccountRef } from '../utils/session';

interface CaseTrackingProps {
  language: Language;
  user?: User | null;
  onNavigateToWorkspace?: (caseId: string) => void;
  onOpenAuth?: () => void;
}

const EFILING_STATUSES = ['submitted', 'registered', 'notified', 'heard', 'decided', 'closed'];
const MEDIATION_STATUSES = [
  "Accord signé / En attente d'homologation",
  'Homologué',
  'Rejeté',
];

interface TimelineStep {
  date: string;
  title: string;
  description: string;
  status: 'completed' | 'current' | 'upcoming';
  courtroom?: string;
}

interface JudicialCase {
  id: string;
  caseNumber: string;
  court: string;
  chamber: string;
  subject: string;
  parties: {
    plaintiff: string;
    defendant: string;
  };
  status: string;
  statusType: 'pending' | 'active' | 'closed';
  registrationDate: string;
  nextHearingDate?: string;
  timeline: TimelineStep[];
  lawyer: {
    name: string;
    barreau: string;
    phone: string;
    email: string;
    address: string;
  };
}

export const CaseTracking: React.FC<CaseTrackingProps> = ({
  language,
  user = null,
  onNavigateToWorkspace,
  onOpenAuth,
}) => {
  const isAr = language === 'ar';
  const canManage = canManageDossiers(user?.role);
  const isAdmin = isAdminRole(user?.role);

  // E-Filing cases persisted in backend
  const [efilingCases, setEfilingCases] = useState<any[]>([]);
  const [loadingEfiling, setLoadingEfiling] = useState(false);
  const [selectedEfilingTrace, setSelectedEfilingTrace] = useState<any | null>(null);
  const [efilingDraftStatus, setEfilingDraftStatus] = useState<Record<string, string>>({});
  const [updatingKey, setUpdatingKey] = useState<string | null>(null);
  const [updateError, setUpdateError] = useState<string | null>(null);

  // Mediation agreements persisted in backend
  const [mediationCases, setMediationCases] = useState<MediationListItem[]>([]);
  const [loadingMediation, setLoadingMediation] = useState(false);
  const [selectedMediationTrace, setSelectedMediationTrace] = useState<MediationRecord | null>(null);
  const [mediationDraftStatus, setMediationDraftStatus] = useState<Record<string, string>>({});

  useEffect(() => {
    // Clear any detail view inherited from a previous role/session.
    setSelectedEfilingTrace(null);
    setSelectedMediationTrace(null);
    setEfilingDraftStatus({});
    setMediationDraftStatus({});
    setUpdateError(null);

    if (!user) {
      // Personal dossier data is never loaded for an anonymous visitor.
      setEfilingCases([]);
      setMediationCases([]);
      setLoadingEfiling(false);
      setLoadingMediation(false);
      return;
    }

    const storedRef = consumeAccountRef('efiling', user.user_id);
    if (storedRef) {
      loadTrace(storedRef);
    }
    const storedMediationRef = consumeAccountRef('mediation', user.user_id);
    if (storedMediationRef) {
      loadMediationTrace(storedMediationRef);
    }
    loadEfilings();
    loadMediations();
  }, [user?.role, user?.user_id]);

  async function loadEfilings() {
    setLoadingEfiling(true);
    try {
      const cases = await api.listEFiling();
      setEfilingCases(cases || []);
    } catch {
      setEfilingCases([]);
    } finally {
      setLoadingEfiling(false);
    }
  }

  async function loadTrace(ref: string) {
    try {
      const detail = await api.getEFiling(ref);
      setSelectedEfilingTrace(detail);
    } catch {
      setSelectedEfilingTrace(null);
    }
  }

  async function loadMediations() {
    setLoadingMediation(true);
    try {
      const cases = await api.listMediation();
      setMediationCases(cases || []);
    } catch {
      setMediationCases([]);
    } finally {
      setLoadingMediation(false);
    }
  }

  async function loadMediationTrace(ref: string) {
    try {
      const detail = await api.getMediation(ref);
      setSelectedMediationTrace(detail);
    } catch {
      setSelectedMediationTrace(null);
    }
  }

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

  const formatEFilingStatus = (value: string) => {
    const frLabels: Record<string, string> = {
      submitted: 'Déposé',
      registered: 'Enregistré',
      notified: 'Notifié',
      heard: 'Audience tenue',
      decided: 'Décidé',
      closed: 'Clôturé',
    };
    if (!isAr) return frLabels[value] || value;
    const labels: Record<string, string> = {
      submitted: 'مودع',
      registered: 'مسجل بكتابة الضبط',
      notified: 'تم التبليغ',
      heard: 'تمت الجلسة',
      decided: 'صدر الحكم',
      closed: 'مغلق',
    };
    return labels[value] || value;
  };

  const handleEFilingStatusUpdate = async (reference: string, currentStatus: string) => {
    const next = efilingDraftStatus[reference];
    if (!next || next === currentStatus) return;
    setUpdatingKey(`efiling:${reference}`);
    setUpdateError(null);
    try {
      await api.updateEFilingStatus(reference, next);
      await loadEfilings();
      if (selectedEfilingTrace?.reference === reference) {
        await loadTrace(reference);
      }
      setEfilingDraftStatus((prev) => {
        const copy = { ...prev };
        delete copy[reference];
        return copy;
      });
    } catch {
      setUpdateError(
        isAr
          ? 'تعذر تحديث حالة الطلب. تحقق من صلاحيات دورك.'
          : 'Impossible de mettre à jour le statut du dossier. Vérifiez vos permissions.',
      );
    } finally {
      setUpdatingKey(null);
    }
  };

  const handleMediationStatusUpdate = async (reference: string, currentStatus: string) => {
    const next = mediationDraftStatus[reference];
    if (!next || next === currentStatus) return;
    setUpdatingKey(`mediation:${reference}`);
    setUpdateError(null);
    try {
      await api.updateMediationStatus(reference, next);
      await loadMediations();
      if (selectedMediationTrace?.reference === reference) {
        await loadMediationTrace(reference);
      }
      setMediationDraftStatus((prev) => {
        const copy = { ...prev };
        delete copy[reference];
        return copy;
      });
    } catch {
      setUpdateError(
        isAr
          ? 'تعذر تحديث حالة محضر الصلح. تحقق من صلاحيات دورك.'
          : 'Impossible de mettre à jour le statut de la médiation. Vérifiez vos permissions.',
      );
    } finally {
      setUpdatingKey(null);
    }
  };

  const demoCases: JudicialCase[] = demoEnabled ? [
    {
      id: 'case_1',
      caseNumber: '2026/8102/1420',
      court: isAr ? 'المحكمة التجارية بالدار البيضاء' : 'Tribunal de Commerce de Casablanca',
      chamber: isAr ? 'غرفة الكراء التجاري والشركات' : 'Chambre des Baux Commerciaux & Sociétés',
      subject: isAr 
        ? 'أداء مبالغ كراء تجاري وفسخ عقد الإيجار للتماطل' 
        : 'Paiement d’arriérés de loyers commerciaux et résiliation de bail commercial',
      parties: {
        plaintiff: 'Société TECH-SOLUTIONS SARL',
        defendant: 'Société IMMO-NORD SARL',
      },
      status: isAr ? 'في المداولة للنطق بالحكم' : 'En délibéré (Prononcé du jugement)',
      statusType: 'active',
      registrationDate: '10/01/2026',
      nextHearingDate: '02/04/2026',
      timeline: [
        {
          date: '10/01/2026',
          title: isAr ? 'تسجيل المقال الافتتاحي وأداء الرسوم' : 'Enregistrement de la requête et paiement de la taxe',
          description: isAr ? 'تم تسجيل المقال رسمياً بكتابة الضبط وإحالة الملف على الهيئة القضائية' : 'Requête visée par le greffe et attribution du numéro de rôle',
          status: 'completed',
        },
        {
          date: '24/01/2026',
          title: isAr ? 'تبليغ الاستدعاء بواسطة مفوض قضائي' : 'Notification de l’assignation par huissier de justice',
          description: isAr ? 'تسليم الاستدعاء وتاريخ أول جلسة للممثل القانوني للمدعى عليها' : 'Signification régulière de l’acte introductif au siège social',
          status: 'completed',
        },
        {
          date: '12/02/2026',
          title: isAr ? 'الجلسة الأولى: تبادل المذكرات الجوابية' : 'Première audience : Échange des mémoires',
          description: isAr ? 'حضور دفاع الطرفين وإيداع مذكرة جوابية من دفاع المطلوب' : 'Dépôt des conclusions en défense par le conseil de la défenderesse',
          status: 'completed',
          courtroom: isAr ? 'القاعة رقم 4' : 'Salle d’audience 4',
        },
        {
          date: '05/03/2026',
          title: isAr ? 'جلسة الرد على الدفوع والمستندات' : 'Audience de réplique et production des pièces',
          description: isAr ? 'إدلاء العارض بكشف الحساب البنكي والإنذار بالوفاء الموجه طبقاً للقانون 49-16' : 'Production des avis bancaires et de la sommation d’huissier',
          status: 'completed',
          courtroom: isAr ? 'القاعة رقم 4' : 'Salle d’audience 4',
        },
        {
          date: '02/04/2026',
          title: isAr ? 'جلسة النطق بالحكم النهائي' : 'Audience de prononcé du jugement',
          description: isAr ? 'حجز الملف للمداولة وإدراج القضية للنطق بالحكم في جلسة علنية' : 'Clôture de l’instruction orale et mise en délibéré',
          status: 'current',
          courtroom: isAr ? 'القاعة رقم 4' : 'Salle d’audience 4',
        },
      ],
      lawyer: {
        name: isAr ? 'الأستاذة فاطمة الزهراء بنجلون' : 'Me Fatima-Zahra Benjelloun',
        barreau: isAr ? 'هيئة المحامين بالدار البيضاء' : 'Barreau de Casablanca',
        phone: '+212 5 22 45 89 12',
        email: 'fz.benjelloun@barreau-casa.ma',
        address: '48, Boulevard d’Anfa, Casablanca',
      },
    },
    {
      id: 'case_2',
      caseNumber: '2026/1504/892',
      court: isAr ? 'المحكمة الابتدائية بالرباط' : 'Tribunal de Première Instance de Rabat',
      chamber: isAr ? 'غرفة النزاعات الاجتماعية والعمالية' : 'Chambre des Conflits Sociaux & du Travail',
      subject: isAr 
        ? 'التعويض عن الطرد التعسفي وفصل الأجراء' 
        : 'Indemnités légales pour licenciement abusif et préavis',
      parties: {
        plaintiff: 'Rachid Bennani',
        defendant: 'Société ATLAS LOGISTICS SA',
      },
      status: isAr ? 'حكم تمهيدي بإجراء خبرة حسابية' : 'Expertise ordonnée (Jugement avant-dire-droit)',
      statusType: 'active',
      registrationDate: '05/02/2026',
      nextHearingDate: '15/04/2026',
      timeline: [
        {
          date: '05/02/2026',
          title: isAr ? 'إيداع الشكوى والمقال العمالي' : 'Dépôt de la requête sociale',
          description: isAr ? 'تسجيل المقال بعد استنفاد محاولة التصالح الودية لدى مفتشية الشغل' : 'Enregistrement de la demande suite au PV de non-conciliation de l’inspection du travail',
          status: 'completed',
        },
        {
          date: '20/02/2026',
          title: isAr ? 'جلسة التصالح القضائي الأولي' : 'Audience de conciliation judiciaire préliminaire',
          description: isAr ? 'فشل محاولة الصلح بين الأجير والمشغل وتأكيد طلبات التعويض' : 'Constat de désaccord entre les parties sur le motif de rupture',
          status: 'completed',
        },
        {
          date: '10/03/2026',
          title: isAr ? 'صدور حكم تمهيدي بندب خبير قضائي' : 'Ordonnance d’expertise comptable',
          description: isAr ? 'تعيين الخبير القضائي لتحديد أقدمية الأجير ومتوسط الأجر والتعويضات المستحقة' : 'Mission confiée à un expert judiciaire assermenté pour calculer les droits légaux',
          status: 'current',
        },
        {
          date: '15/04/2026',
          title: isAr ? 'إيداع تقرير الخبرة الحسابية' : 'Dépôt du rapport d’expertise au greffe',
          description: isAr ? 'مناقشة مستنتجات الخبرة الحسابية وجواب دفاع الطرفين' : 'Communication du rapport aux avocats pour observations écrites',
          status: 'upcoming',
        },
      ],
      lawyer: {
        name: isAr ? 'الأستاذ محمد التازي' : 'Me Mohamed Tazi',
        barreau: isAr ? 'هيئة المحامين بالرباط' : 'Barreau de Rabat',
        phone: '+212 5 37 70 14 30',
        email: 'm.tazi@barreau-rabat.ma',
        address: '15, Avenue Mohammed V, Rabat',
      },
    },
    {
      id: 'case_3',
      caseNumber: '2025/1601/3421',
      court: isAr ? 'قسم قضاء الأسرة بمراكش' : 'Section de la Famille - Marrakech',
      chamber: isAr ? 'غرفة النفقة وحضانة الأطفال' : 'Chambre de la Pension & Garde',
      subject: isAr 
        ? 'تحديد واجبات النفقة والسكنى للأبناء المحضونين' 
        : 'Fixation de la pension alimentaire et charges de logement des enfants',
      parties: {
        plaintiff: 'Khadija El Idrissi',
        defendant: 'Omar Mansouri',
      },
      status: isAr ? 'صدر حكم قضائي نهائي مشمول بالنفاذ المعجل' : 'Jugement définitif rendu (Exécution provisoire)',
      statusType: 'closed',
      registrationDate: '14/11/2025',
      timeline: [
        {
          date: '14/11/2025',
          title: isAr ? 'تقديم طلب النفقة' : 'Dépôt de la demande en pension',
          description: isAr ? 'تسجيل الطلب الاستعجالي للنفقة بناء على مقتضيات المادة 190 من مدونة الأسرة' : 'Dépôt de la requête en référé alimentaire (Art. 190 Moudawana)',
          status: 'completed',
        },
        {
          date: '02/12/2025',
          title: isAr ? 'البحث الاجتماعي في دخل الملزم بالنفقة' : 'Enquête sur les revenus du débiteur',
          description: isAr ? 'الإدلاء بالإقرارات الضريبية والدخل السنوي للزوج' : 'Justificatifs de salaires et situation patrimoniale produits',
          status: 'completed',
        },
        {
          date: '15/01/2026',
          title: isAr ? 'النطق بالحكم النهائي بالنفقة' : 'Prononcé du jugement exécutoire',
          description: isAr ? 'الحكم بتحديد مبلغ 4.500 درهم شهرياً مع شمول الحكم بالنفاذ المعجل بقوة القانون' : 'Condamnation à verser 4.500 MAD/mois assortie de l’exécution provisoire de droit',
          status: 'completed',
        },
      ],
      lawyer: {
        name: isAr ? 'الأستاذة نادية برادة' : 'Me Nadia Berrada',
        barreau: isAr ? 'هيئة المحامين بمراكش' : 'Barreau de Marrakech',
        phone: '+212 5 24 43 12 78',
        email: 'n.berrada@barreau-marrakech.ma',
        address: '22, Avenue Guéliz, Marrakech',
      },
    },
  ] : [];

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCase, setSelectedCase] = useState<JudicialCase>(demoCases[0]);
  const [contactSuccess, setContactSuccess] = useState<string | null>(null);

  const filteredCases = demoCases.filter(c => 
    c.caseNumber.includes(searchQuery.trim()) ||
    c.court.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.parties.plaintiff.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.parties.defendant.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleContactLawyer = (lawyerName: string) => {
    setContactSuccess(
      isAr 
        ? `تم إرسال إشعار فوري لمكتب ${lawyerName}. سيتواصل معك المساعد القضائي في غضون ساعتين.` 
        : `Une notification immédiate a été transmise au cabinet de ${lawyerName}. Vous serez recontacté sous deux heures.`
    );
    setTimeout(() => setContactSuccess(null), 6000);
  };

  return (
    <div style={{ maxWidth: 1140, margin: '24px auto', padding: '0 16px' }}>
      <RoleBanner user={user} language={language} context="tracking" onOpenAuth={onOpenAuth} />
      {!canManage && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12,
          flexWrap: 'wrap',
          padding: '10px 14px',
          marginBottom: 16,
          borderRadius: 8,
          border: '1px solid #e2e8f0',
          backgroundColor: '#f8fafc',
          fontSize: 12.5,
          color: '#475569',
        }}>
          <span>
            {!user
              ? isAr
                ? 'سجّل الدخول لعرض ملفاتك ومحاضر الصلح الخاصة بحسابك فقط.'
                : 'Connectez-vous pour afficher uniquement vos dossiers et accords personnels.'
              : isAr
                ? 'يمكنك تتبع ملفاتك الخاصة. تحديث الحالات الرسمية محفوظ للمحامين والمسؤولين.'
                : 'Vous suivez vos propres dossiers. La mise à jour des statuts officiels est réservée aux avocats et aux administrateurs.'}
          </span>
          {onOpenAuth && (
            <button
              type="button"
              onClick={onOpenAuth}
              style={{
                border: '1px solid var(--primary-navy)',
                backgroundColor: '#ffffff',
                color: 'var(--primary-navy)',
                borderRadius: 6,
                padding: '5px 10px',
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              {!user
                ? isAr
                  ? 'تسجيل الدخول'
                  : 'Se connecter'
                : isAr
                  ? 'تبديل الدور'
                  : 'Changer de rôle'}
            </button>
          )}
        </div>
      )}
      {updateError && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '10px 14px',
          marginBottom: 16,
          borderRadius: 8,
          border: '1px solid #fecaca',
          backgroundColor: '#fef2f2',
          color: '#991b1b',
          fontSize: 12.5,
        }}>
          <AlertCircle size={15} />
          <span>{updateError}</span>
        </div>
      )}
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
              backgroundColor: 'var(--legal-gold)',
              color: '#ffffff',
              padding: 10,
              borderRadius: 8,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              <FolderSearch size={26} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                  {isAr ? 'تتبع الملفات والقضايا القضائية' : 'Suivi de Dossiers Judiciaires (Mahakim)'}
                </h2>
                <span style={{
                  backgroundColor: '#eff6ff',
                  color: '#1e40af',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: 12,
                  border: '1px solid #bfdbfe',
                }}>
                  {isAr ? 'محاكم المملكة المغربية' : 'Juridictions du Maroc'}
                </span>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                {isAr
                  ? 'الاستعلام الفوري عن مراحل سير الدعوى وجدول الجلسات والتنسيق المباشر مع هيئة الدفاع'
                  : 'Consultation en temps réel des étapes de la procédure, des audiences et liaison avec l’avocat'}
              </p>
          <nav className="procedure-links" aria-label={isAr ? "أقسام الصفحة" : "Sections du parcours"}>
            {demoEnabled && <a href="#CaseTracking-dossiers">{isAr ? "الملفات" : "Dossiers"}</a>}
            <a href="#CaseTracking-depots">{isAr ? "الطلبات المودعة" : "Dépôts"}</a>
            <a href="#CaseTracking-mediations">{isAr ? "الوساطات" : "Médiations"}</a>
          </nav>
            </div>
          </div>
        </div>

        {/* Search Bar */}
        {demoEnabled && <div style={{
          position: 'relative',
          marginBottom: 24,
        }}>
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
            placeholder={isAr ? 'ابحث برقم الملف (مثال: 2026/8102/1420)، اسم المحكمة أو أطراف النزاع...' : 'Rechercher par numéro de dossier (ex: 2026/8102/1420), tribunal ou partie...'}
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
        </div>}

        {contactSuccess && (
          <div style={{
            backgroundColor: '#ecfdf5',
            color: '#065f46',
            border: '1px solid #a7f3d0',
            padding: '12px 16px',
            borderRadius: 8,
            marginBottom: 20,
            fontSize: 13,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}>
            <CheckCircle2 size={16} />
            <span>{contactSuccess}</span>
          </div>
        )}

        {/* Main Grid: Cases List & Details */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 320px), 1fr))',
          gap: 24,
        }}>
          {demoEnabled && <>
          {/* Column 1: List of Cases */}
          <div>
            <h3 tabIndex={-1} id="CaseTracking-dossiers" style={{ fontSize: 14, fontWeight: 700, color: '#334155', marginBottom: 12, textTransform: 'uppercase' }}>
              {isAr ? 'ملفاتك القضائية الجارية' : 'Vos Dossiers Judiciaires'} ({filteredCases.length})
            </h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {filteredCases.map((c) => {
                const isSelected = selectedCase.id === c.id;
                return (
                  <div
                    key={c.id}
                    onClick={() => setSelectedCase(c)}
                    style={{
                      padding: 16,
                      borderRadius: 8,
                      border: isSelected ? '2px solid var(--legal-gold)' : '1px solid #e2e8f0',
                      backgroundColor: isSelected ? '#fffbeb' : '#ffffff',
                      cursor: 'pointer',
                      transition: 'all 0.2s',
                      boxShadow: isSelected ? '0 2px 8px rgba(217,119,6,0.1)' : 'none',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <span style={{ fontSize: 13, fontWeight: 800, color: 'var(--primary-navy)' }}>
                        {c.caseNumber}
                      </span>
                      <span style={{
                        fontSize: 10.5,
                        fontWeight: 700,
                        padding: '2px 8px',
                        borderRadius: 10,
                        backgroundColor: c.statusType === 'closed' ? '#dcfce7' : '#fef3c7',
                        color: c.statusType === 'closed' ? '#15803d' : '#b45309',
                      }}>
                        {c.statusType === 'closed' ? (isAr ? 'محكوم' : 'Jugé') : (isAr ? 'رائج' : 'En cours')}
                      </span>
                    </div>

                    <div style={{ fontSize: 12, color: 'var(--text-primary)', fontWeight: 600, marginBottom: 4 }}>
                      {c.court}
                    </div>

                    <div style={{ fontSize: 11.5, color: '#64748b', marginBottom: 8, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {c.subject}
                    </div>

                    <div style={{ fontSize: 11, color: '#0369a1', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 4 }}>
                      <Calendar size={12} />
                      <span>{isAr ? 'تاريخ التسجيل:' : 'Enregistré le :'} {c.registrationDate}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Column 2: Detailed View of Selected Case */}
          <div style={{
            backgroundColor: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 8,
            padding: 24,
          }}>
            {/* Case Details Header */}
            <div style={{ borderBottom: '1px solid #e2e8f0', paddingBottom: 16, marginBottom: 20 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
                <span style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>
                  {selectedCase.court} • {selectedCase.chamber}
                </span>
                <span style={{
                  backgroundColor: '#eff6ff',
                  color: '#1d4ed8',
                  fontSize: 11.5,
                  fontWeight: 700,
                  padding: '3px 10px',
                  borderRadius: 12,
                  border: '1px solid #bfdbfe',
                }}>
                  {selectedCase.status}
                </span>
              </div>

              <h3 tabIndex={-1} id="CaseTracking-detail" style={{ fontSize: 17, fontWeight: 800, color: 'var(--primary-navy)', marginTop: 8, marginBottom: 4 }}>
                {selectedCase.caseNumber}
              </h3>
              <p style={{ fontSize: 13, color: '#334155', fontWeight: 500, margin: 0 }}>
                {selectedCase.subject}
              </p>
            </div>

            {/* Parties Info */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 200px), 1fr))',
              gap: 12,
              backgroundColor: '#ffffff',
              border: '1px solid #e2e8f0',
              borderRadius: 6,
              padding: 12,
              marginBottom: 20,
              fontSize: 12.5,
            }}>
              <div>
                <span style={{ color: '#0369a1', fontWeight: 700 }}>{isAr ? 'الطرف المدعي:' : 'Demandeur :'} </span>
                <span>{selectedCase.parties.plaintiff}</span>
              </div>
              <div>
                <span style={{ color: '#b91c1c', fontWeight: 700 }}>{isAr ? 'الطرف المدعى عليه:' : 'Défendeur :'} </span>
                <span>{selectedCase.parties.defendant}</span>
              </div>
            </div>

            {/* Timeline */}
            <h4 style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Clock size={16} color="var(--legal-gold)" />
              <span>{isAr ? 'المسار الإجرائي وتوالي الجلسات' : 'Chronologie des Audiences & Procédures'}</span>
            </h4>

            <div style={{ position: 'relative', marginInlineStart: 12, marginBottom: 24 }}>
              {/* Vertical line */}
              <div style={{
                position: 'absolute',
                top: 6,
                bottom: 6,
                [isAr ? 'right' : 'left']: 6,
                width: 2,
                backgroundColor: '#cbd5e1',
              }} />

              <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                {selectedCase.timeline.map((step, idx) => {
                  const isDone = step.status === 'completed';
                  const isCur = step.status === 'current';

                  return (
                    <div key={idx} style={{
                      position: 'relative',
                      display: 'flex',
                      gap: 14,
                      alignItems: 'flex-start',
                      paddingInlineStart: 26,
                    }}>
                      {/* Dot */}
                      <div style={{
                        position: 'absolute',
                        top: 2,
                        [isAr ? 'right' : 'left']: 0,
                        width: 14,
                        height: 14,
                        borderRadius: '50%',
                        backgroundColor: isDone ? '#059669' : (isCur ? '#d97706' : '#94a3b8'),
                        border: '2px solid #ffffff',
                        boxShadow: '0 0 0 2px #cbd5e1',
                      }} />

                      <div style={{ flex: 1, backgroundColor: '#ffffff', border: '1px solid #e2e8f0', borderRadius: 6, padding: '10px 14px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                          <span style={{ fontSize: 12.5, fontWeight: 700, color: 'var(--primary-navy)' }}>
                            {step.title}
                          </span>
                          <span style={{ fontSize: 11, fontWeight: 600, color: '#64748b' }}>
                            {step.date}
                          </span>
                        </div>
                        <p style={{ fontSize: 12, color: '#475569', margin: 0, lineHeight: 1.5 }}>
                          {step.description}
                        </p>
                        {step.courtroom && (
                          <span style={{ display: 'inline-block', marginTop: 6, fontSize: 11, fontWeight: 600, color: '#b45309', backgroundColor: '#fef3c7', padding: '2px 6px', borderRadius: 4 }}>
                            {step.courtroom}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Lawyer Section (المحامون) */}
            <div style={{
              backgroundColor: '#ffffff',
              border: '1px solid var(--border-subtle)',
              borderInlineStart: '4px solid var(--legal-gold)',
              borderRadius: 6,
              padding: 16,
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <UserCheck size={18} color="var(--legal-gold)" />
                  <div>
                    <span style={{ fontSize: 11, color: '#64748b', textTransform: 'uppercase', fontWeight: 600 }}>
                      {isAr ? 'الأستاذ(ة) المحامي(ة) الموكل بالملف' : 'Avocat Référent en Charge'}
                    </span>
                    <h5 style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                      {selectedCase.lawyer.name}
                    </h5>
                  </div>
                </div>

                <span style={{
                  fontSize: 11,
                  backgroundColor: '#f1f5f9',
                  color: '#334155',
                  padding: '3px 8px',
                  borderRadius: 6,
                  fontWeight: 600,
                }}>
                  {selectedCase.lawyer.barreau}
                </span>
              </div>

              <div style={{ fontSize: 12, color: '#475569', display: 'flex', flexDirection: 'column', gap: 4, marginBottom: 12 }}>
                <div><strong>{isAr ? 'العنوان المهني:' : 'Adresse du cabinet :'}</strong> {selectedCase.lawyer.address}</div>
                <div><strong>{isAr ? 'الهاتف المباشر:' : 'Téléphone :'}</strong> {selectedCase.lawyer.phone}</div>
                <div><strong>{isAr ? 'البريد الإلكتروني:' : 'Email :'}</strong> {selectedCase.lawyer.email}</div>
              </div>

              <button
                type="button"
                onClick={() => handleContactLawyer(selectedCase.lawyer.name)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 8,
                  width: '100%',
                  padding: '9px 16px',
                  borderRadius: 6,
                  backgroundColor: 'var(--primary-navy)',
                  color: '#ffffff',
                  fontSize: 12.5,
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: 'none',
                  marginBottom: 8,
                }}
              >
                <Phone size={14} color="var(--legal-gold)" />
                <span>{isAr ? 'طلب موعد أو استفسار عاجل من المحامي' : 'Contacter le Cabinet / Demander un Point'}</span>
              </button>

              {onNavigateToWorkspace && (
                <button
                  type="button"
                  onClick={() => onNavigateToWorkspace(selectedCase.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 8,
                    width: '100%',
                    padding: '8px 16px',
                    borderRadius: 6,
                    backgroundColor: '#f1f5f9',
                    border: '1px solid #cbd5e1',
                    color: 'var(--primary-navy)',
                    fontSize: 12,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  <ExternalLink size={13} color="var(--primary-accent)" />
                  <span>{isAr ? 'فتح فضاء التبادل والمستندات الخاص بهذا الملف' : 'Accéder à l’Espace d’Échange de ce Dossier'}</span>
                </button>
              )}
            </div>
          </div>
        </>}
        {/* E-Filing persisted cases section */}
        {loadingEfiling ? (
          <div id="CaseTracking-depots" style={{ padding: 20, textAlign: 'center', color: '#64748b' }}>
            {isAr ? 'جاري تحميل الملفات…' : 'Chargement des dossiers…'}
          </div>
        ) : (
          <div id="CaseTracking-depots" style={{ gridColumn: '1 / -1', padding: 20, marginTop: 30, borderTop: '2px solid var(--border-subtle)' }}>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
              <FileText size={16} color="var(--primary-accent)" />
              <span>{isAr ? 'الطلبات المودعة (E-Filing)' : 'Dossiers Déposés (E-Filing)'}</span>
            </h3>
            {efilingCases.length === 0 ? (
              <div style={{ padding: 20, textAlign: 'center', color: '#64748b' }}>
                {isAr ? 'لا توجد طلبات مودعة.' : 'Aucun dossier déposé.'}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {efilingCases.map((c) => (
                  <div key={c.reference} style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    background: '#ffffff',
                    border: '1px solid #e2e8f0',
                    borderRadius: 8,
                    padding: 14,
                    cursor: 'pointer',
                  }}
                  onClick={() => loadTrace(c.reference)}>
                    <div>
                      <div style={{ fontWeight: 700, color: '#0f172a', fontSize: 13 }}>{c.reference}</div>
                      <div style={{ fontSize: 12, color: '#64748b' }}>{c.claim_subject}</div>
                      <div style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>{c.city} • {c.court_type}</div>
                    </div>
                    <div
                      style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', justifyContent: 'flex-end' }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      {!canManage && (
                        <span style={{ fontSize: 12, fontWeight: 600, color: c.status === 'submitted' ? '#b45309' : '#047857' }}>
                          {formatEFilingStatus(c.status)}
                        </span>
                      )}
                      {canManage && (
                        <>
                          <select
                            aria-label={isAr ? 'حالة الطلب' : 'Statut du dossier'}
                            value={efilingDraftStatus[c.reference] ?? c.status}
                            onChange={(e) =>
                              setEfilingDraftStatus((prev) => ({ ...prev, [c.reference]: e.target.value }))
                            }
                            style={{
                              fontSize: 12,
                              fontWeight: 600,
                              padding: '4px 8px',
                              borderRadius: 6,
                              border: '1px solid #cbd5e1',
                              backgroundColor: '#ffffff',
                              color: c.status === 'submitted' ? '#b45309' : '#047857',
                            }}
                          >
                            {EFILING_STATUSES.map((s) => (
                              <option key={s} value={s}>{formatEFilingStatus(s)}</option>
                            ))}
                          </select>
                          <button
                            type="button"
                            onClick={() => handleEFilingStatusUpdate(c.reference, c.status)}
                            disabled={updatingKey === `efiling:${c.reference}` || (efilingDraftStatus[c.reference] ?? c.status) === c.status}
                            style={{
                              fontSize: 12,
                              fontWeight: 600,
                              padding: '4px 10px',
                              borderRadius: 6,
                              border: 'none',
                              backgroundColor: 'var(--primary-navy)',
                              color: '#ffffff',
                              cursor: 'pointer',
                              opacity:
                                updatingKey === `efiling:${c.reference}` ||
                                (efilingDraftStatus[c.reference] ?? c.status) === c.status
                                  ? 0.5
                                  : 1,
                            }}
                          >
                            {updatingKey === `efiling:${c.reference}`
                              ? (isAr ? '…' : '…')
                              : (isAr ? 'تحديث' : 'Mettre à jour')}
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
            {selectedEfilingTrace && (
              <div style={{ marginTop: 24, padding: 20, background: '#f8fafc', borderRadius: 8, border: '1px solid #e2e8f0' }}>
                <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 12 }}>
                  {isAr ? 'سجل التتبع والتدقيق' : 'Journal de Traçabilité'}
                </h4>
                <div style={{ fontSize: 12, color: '#64748b', marginBottom: 12 }}>
                  <strong>{isAr ? 'مرجع:' : 'Référence:'}</strong> {selectedEfilingTrace.reference}
                  <span style={{ marginInlineStart: 12 }}><strong>{isAr ? 'حالة:' : 'Statut:'}</strong> {formatEFilingStatus(selectedEfilingTrace.status)}</span>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {selectedEfilingTrace.traces && selectedEfilingTrace.traces.map((t: any, i: number) => (
                    <div key={i} style={{
                      display: 'flex',
                      flexDirection: 'column',
                      borderInlineStart: '3px solid var(--primary-navy)',
                      paddingInlineStart: 10,
                      marginBottom: 8,
                    }}>
                      <div style={{ fontSize: 11, color: '#64748b', marginBottom: 2 }}>{new Date(t.created_at).toLocaleString()}</div>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>{t.event}</div>
                      <div style={{ fontSize: 12, color: '#334155' }}>{formatEFilingStatus(t.status)}</div>
                      {t.details && <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{t.details}</div>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Mediation agreements persisted in backend */}
        {loadingMediation ? (
          <div id="CaseTracking-mediations" style={{ gridColumn: '1 / -1', padding: 20, textAlign: 'center', color: '#64748b' }}>
            {isAr ? 'جاري تحميل محاضر الصلح…' : 'Chargement des accords de médiation…'}
          </div>
        ) : (
          <div id="CaseTracking-mediations" style={{ gridColumn: '1 / -1', padding: 20, marginTop: 30, borderTop: '2px solid var(--border-subtle)' }}>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Handshake size={16} color="#059669" />
              <span>{isAr ? 'محاضر الصلح والوساطة' : 'Accords de Médiation'}</span>
            </h3>

            {mediationCases.length === 0 ? (
              <div style={{ padding: 20, textAlign: 'center', color: '#64748b' }}>
                {isAr ? 'لا توجد محاضر صلح مسجلة.' : 'Aucun accord de médiation enregistré.'}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {mediationCases.map((m) => (
                  <div
                    key={m.reference}
                    onClick={() => loadMediationTrace(m.reference)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      flexWrap: 'wrap',
                      background: '#ffffff',
                      border: '1px solid #e2e8f0',
                      borderRadius: 8,
                      padding: 14,
                      cursor: 'pointer',
                      textAlign: 'start',
                    }}
                  >
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontWeight: 700, color: '#0f172a', fontSize: 13 }}>{m.reference}</div>
                      <div style={{ fontSize: 12, color: '#334155', marginTop: 2 }}>
                        {m.party_one_name} ↔ {m.party_two_name}
                      </div>
                      <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>{m.dispute_subject}</div>
                      <div style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>
                        {m.mediator_name}
                        {m.amount != null ? ` • ${m.amount.toLocaleString(isAr ? 'ar-MA' : 'fr-FR')} MAD` : ''}
                      </div>
                    </div>
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 8,
                        flexWrap: 'wrap',
                        justifyContent: 'flex-end',
                        textAlign: 'end',
                      }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      {!canManage && (
                        <span style={{
                          fontSize: 12,
                          fontWeight: 600,
                          color: m.status === 'Homologué' ? '#047857' : (m.status === 'Rejeté' ? '#b91c1c' : '#b45309'),
                        }}>
                          {formatMediationStatus(m.status)}
                        </span>
                      )}
                      {canManage && (
                        <>
                          <select
                            aria-label={isAr ? 'حالة محضر الصلح' : 'Statut de la médiation'}
                            value={mediationDraftStatus[m.reference] ?? m.status}
                            onChange={(e) =>
                              setMediationDraftStatus((prev) => ({ ...prev, [m.reference]: e.target.value }))
                            }
                            style={{
                              fontSize: 12,
                              fontWeight: 600,
                              padding: '4px 8px',
                              borderRadius: 6,
                              border: '1px solid #cbd5e1',
                              backgroundColor: '#ffffff',
                              color: m.status === 'Homologué' ? '#047857' : (m.status === 'Rejeté' ? '#b91c1c' : '#b45309'),
                            }}
                          >
                            {MEDIATION_STATUSES.map((s) => (
                              <option key={s} value={s}>{formatMediationStatus(s)}</option>
                            ))}
                          </select>
                          <button
                            type="button"
                            onClick={() => handleMediationStatusUpdate(m.reference, m.status)}
                            disabled={updatingKey === `mediation:${m.reference}` || (mediationDraftStatus[m.reference] ?? m.status) === m.status}
                            style={{
                              fontSize: 12,
                              fontWeight: 600,
                              padding: '4px 10px',
                              borderRadius: 6,
                              border: 'none',
                              backgroundColor: '#059669',
                              color: '#ffffff',
                              cursor: 'pointer',
                              opacity:
                                updatingKey === `mediation:${m.reference}` ||
                                (mediationDraftStatus[m.reference] ?? m.status) === m.status
                                  ? 0.5
                                  : 1,
                            }}
                          >
                            {updatingKey === `mediation:${m.reference}`
                              ? (isAr ? '…' : '…')
                              : (isAr ? 'تحديث' : 'Mettre à jour')}
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {selectedMediationTrace && (
              <div style={{ marginTop: 24, padding: 20, background: '#f8fafc', borderRadius: 8, border: '1px solid #e2e8f0' }}>
                <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 12 }}>
                  {isAr ? 'سجل تتبع محضر الصلح' : 'Journal de Traçabilité de la Médiation'}
                </h4>
                <div style={{ fontSize: 12, color: '#64748b', marginBottom: 12 }}>
                  <strong>{isAr ? 'مرجع:' : 'Référence:'}</strong> {selectedMediationTrace.reference}
                  <span style={{ marginInlineStart: 12 }}>
                    <strong>{isAr ? 'حالة:' : 'Statut:'}</strong> {formatMediationStatus(selectedMediationTrace.status)}
                  </span>
                </div>
                {selectedMediationTrace.amount != null && (
                  <div style={{ fontSize: 12, color: '#334155', marginBottom: 8 }}>
                    <strong>{isAr ? 'المبلغ:' : 'Montant:'}</strong>{' '}
                    {selectedMediationTrace.amount.toLocaleString(isAr ? 'ar-MA' : 'fr-FR')} MAD
                    {selectedMediationTrace.payment_schedule ? ` • ${selectedMediationTrace.payment_schedule}` : ''}
                  </div>
                )}
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {selectedMediationTrace.traces && selectedMediationTrace.traces.map((t, i) => (
                    <div key={t.id || i} style={{
                      display: 'flex',
                      flexDirection: 'column',
                      borderInlineStart: '3px solid #059669',
                      paddingInlineStart: 10,
                      marginBottom: 8,
                      textAlign: 'start',
                    }}>
                      <div style={{ fontSize: 11, color: '#64748b', marginBottom: 2 }}>
                        {new Date(t.created_at).toLocaleString(isAr ? 'ar-MA' : 'fr-FR')}
                      </div>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>{t.event}</div>
                      <div style={{ fontSize: 12, color: '#334155' }}>{formatMediationStatus(t.status)}</div>
                      {t.details && <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{t.details}</div>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
        </div>
      </div>
    </div>
  );
};
