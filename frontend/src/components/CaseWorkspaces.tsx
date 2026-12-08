import React, { useEffect, useState } from 'react';
import { 
  Briefcase, 
  MessageSquare, 
  FolderLock, 
  FileText, 
  Send, 
  Upload, 
  Download, 
  CheckCircle2, 
  UserCheck, 
  Phone, 
  Mail, 
  ExternalLink,
  Calendar,
  Lock,
  ArrowRight,
  ShieldCheck,
  Building2
} from 'lucide-react';
import { Language, User } from '../types';
import { RoleBanner } from './RoleBanner';

interface CaseWorkspacesProps {
  language: Language;
  user?: User | null;
  onOpenAuth?: () => void;
  onNavigateToTab?: (tab: string) => void;
}

interface CaseMessage {
  id: string;
  senderName: string;
  senderRole: 'lawyer' | 'client' | 'clerk';
  content: string;
  timestamp: string;
}

interface CaseDocument {
  id: string;
  name: string;
  category: string;
  uploadedBy: string;
  date: string;
  status: 'validated' | 'pending' | 'served';
  size: string;
}

interface CaseItem {
  id: string;
  caseNumber: string;
  title: string;
  court: string;
  nextHearing: string;
  lawyer: {
    name: string;
    barreau: string;
    phone: string;
    email: string;
    status: 'online' | 'busy' | 'court';
  };
  messages: CaseMessage[];
  documents: CaseDocument[];
}

export const CaseWorkspaces: React.FC<CaseWorkspacesProps> = ({
  language,
  user = null,
  onOpenAuth,
  onNavigateToTab,
}) => {
  const isAr = language === 'ar';

  const initialCases: CaseItem[] = [
    {
      id: '2026_8102_1420',
      caseNumber: '2026/8102/1420',
      title: isAr ? 'نزاع كراء تجاري وإفراغ للتماطل' : 'Contentieux de bail commercial et arriérés',
      court: isAr ? 'المحكمة التجارية بالدار البيضاء' : 'Tribunal de Commerce de Casablanca',
      nextHearing: '02/04/2026',
      lawyer: {
        name: isAr ? 'الأستاذة فاطمة الزهراء بنجلون' : 'Me Fatima-Zahra Benjelloun',
        barreau: isAr ? 'هيئة المحامين بالدار البيضاء' : 'Barreau de Casablanca',
        phone: '+212 5 22 45 89 12',
        email: 'fz.benjelloun@barreau-casa.ma',
        status: 'online',
      },
      messages: [
        {
          id: 'm1',
          senderName: isAr ? 'الأستاذة فاطمة الزهراء بنجلون' : 'Me Fatima-Zahra Benjelloun',
          senderRole: 'lawyer',
          content: isAr
            ? 'مرحباً، تم إيداع المذكرة التعقيبية لدى كتابة الضبط بالقاعة رقم 4. أرجو موافاتي بآخر إشعار بنكي بالأداء إن وُجد قبل جلسة المداولة.'
            : 'Bonjour, les conclusions en réplique ont été dûment déposées au greffe. Merci de me transmettre le dernier relevé bancaire certifié avant la mise en délibéré.',
          timestamp: '28/02/2026 10:15',
        },
        {
          id: 'm2',
          senderName: isAr ? 'المدعي (أنت)' : 'Client (Vous)',
          senderRole: 'client',
          content: isAr
            ? 'تم إرفاق الكشف البنكي ووصل الإنذار في صندوق الوثائق المشترك. هل حضورنا إلزامي في جلسة 02 أبريل؟'
            : 'Le relevé bancaire et le PV de sommation ont été versés dans le coffre-fort documentaire. Notre présence est-elle requise à l’audience du 2 avril ?',
          timestamp: '28/02/2026 11:40',
        },
        {
          id: 'm3',
          senderName: isAr ? 'الأستاذة فاطمة الزهراء بنجلون' : 'Me Fatima-Zahra Benjelloun',
          senderRole: 'lawyer',
          content: isAr
            ? 'الملف محجوز للمداولة فقط، حضور الدفاع كافٍ قانوناً وسأبلغكم بمنطوق الحكم فور صدوره.'
            : 'L’affaire est en délibéré pour prononcé du jugement : la présence de votre avocat suffit. Je vous communiquerai la minute dès son prononcé.',
          timestamp: '28/02/2026 14:05',
        },
      ],
      documents: [
        {
          id: 'd1',
          name: 'Requete_Introductive_Signee.pdf',
          category: isAr ? 'مقال افتتاحي' : 'Requête introductive',
          uploadedBy: isAr ? 'هيئة الدفاع' : 'Avocat',
          date: '10/01/2026',
          status: 'served',
          size: '1.4 Mo',
        },
        {
          id: 'd2',
          name: 'PV_Sommation_Huissier_Justice.pdf',
          category: isAr ? 'محضر تبليغ' : 'Signification d’huissier',
          uploadedBy: isAr ? 'مفوض قضائي' : 'Huissier',
          date: '24/01/2026',
          status: 'validated',
          size: '890 Ko',
        },
        {
          id: 'd3',
          name: 'Conclusions_Reponse_Defendeur.pdf',
          category: isAr ? 'مذكرة جوابية' : 'Mémoire en défense',
          uploadedBy: isAr ? 'كتابة الضبط' : 'Greffe',
          date: '12/02/2026',
          status: 'validated',
          size: '1.1 Mo',
        },
      ],
    },
    {
      id: '2026_1504_892',
      caseNumber: '2026/1504/892',
      title: isAr ? 'نزاع شغل وتعويض عن الفصل التعسفي' : 'Conflit de travail et licenciement abusif',
      court: isAr ? 'المحكمة الابتدائية بالرباط' : 'Tribunal de Première Instance de Rabat',
      nextHearing: '15/04/2026',
      lawyer: {
        name: isAr ? 'الأستاذ محمد التازي' : 'Me Mohamed Tazi',
        barreau: isAr ? 'هيئة المحامين بالرباط' : 'Barreau de Rabat',
        phone: '+212 5 37 70 14 30',
        email: 'm.tazi@barreau-rabat.ma',
        status: 'court',
      },
      messages: [
        {
          id: 'm10',
          senderName: isAr ? 'الأستاذ محمد التازي' : 'Me Mohamed Tazi',
          senderRole: 'lawyer',
          content: isAr
            ? 'تم الاتصال بالخبير القضائي المحاسباتي المعين وسيقوم باستدعائنا لجلسة الخبرة خلال الأسبوع القادم.'
            : 'L’expert-comptable désigné a confirmé la tenue de la première réunion d’expertise pour la semaine prochaine.',
          timestamp: '15/02/2026 16:30',
        },
      ],
      documents: [
        {
          id: 'd10',
          name: 'Contrat_Travail_CDI_Fiches_Paie.pdf',
          category: isAr ? 'عقد الشغل وبيانات الأجر' : 'Contrat CDI & Bulletins',
          uploadedBy: isAr ? 'الموكل' : 'Client',
          date: '05/02/2026',
          status: 'validated',
          size: '2.5 Mo',
        },
        {
          id: 'd11',
          name: 'Jugement_Avant_Dire_Droit_Expertise.pdf',
          category: isAr ? 'حكم تمهيدي' : 'Jugement avant-dire-droit',
          uploadedBy: isAr ? 'كتابة الضبط' : 'Greffe',
          date: '10/03/2026',
          status: 'served',
          size: '950 Ko',
        },
      ],
    },
  ];

  const [cases, setCases] = useState<CaseItem[]>(initialCases);
  const [activeCaseId, setActiveCaseId] = useState<string>(initialCases[0].id);
  const [activeSubTab, setActiveSubTab] = useState<'messages' | 'documents' | 'lawyer'>('messages');
  const [newMsgText, setNewMsgText] = useState('');
  const [newDocName, setNewDocName] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  const activeCase = cases.find(c => c.id === activeCaseId) || cases[0];

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 3200);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const handleDownload = (doc: CaseDocument) => {
    setNotice(
      isAr
        ? `تم تجهيز « ${doc.name} » للتحميل.`
        : `« ${doc.name} » est prêt à être téléchargé.`,
    );
  };

  const handleSendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMsgText.trim()) return;

    const newMsg: CaseMessage = {
      id: `msg_${Date.now()}`,
      senderName: isAr ? 'المدعي (أنت)' : 'Client (Vous)',
      senderRole: 'client',
      content: newMsgText.trim(),
      timestamp: new Date().toLocaleString(isAr ? 'ar-MA' : 'fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }),
    };

    setCases(prev => prev.map(c => {
      if (c.id === activeCaseId) {
        return { ...c, messages: [...c.messages, newMsg] };
      }
      return c;
    }));

    setNewMsgText('');
  };

  const handleAddDocument = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDocName.trim()) return;

    const newDoc: CaseDocument = {
      id: `doc_${Date.now()}`,
      name: newDocName.trim().endsWith('.pdf') ? newDocName.trim() : `${newDocName.trim()}.pdf`,
      category: isAr ? 'مستند إثبات تكميلي' : 'Pièce complémentaire',
      uploadedBy: isAr ? 'الموكل' : 'Client',
      date: new Date().toLocaleDateString(isAr ? 'ar-MA' : 'fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' }),
      status: 'pending',
      size: '1.2 Mo',
    };

    setCases(prev => prev.map(c => {
      if (c.id === activeCaseId) {
        return { ...c, documents: [...c.documents, newDoc] };
      }
      return c;
    }));

    setNewDocName('');
  };

  if (!user) {
    return (
      <div className="case-shell">
        <div className="case-card">
          <RoleBanner user={null} language={language} context="tracking" onOpenAuth={onOpenAuth} />
          <div style={{ padding: '32px 20px', textAlign: 'center', color: 'var(--text-muted)', fontSize: 13.5 }}>
            {isAr
              ? 'فضاء التبادل خاص بملفاتك. يرجى تسجيل الدخول للوصول إلى مراسلاتك ومستنداتك.'
              : 'Cet espace d’échange est propre à vos dossiers. Connectez-vous pour accéder à vos messages et documents.'}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="case-shell">
      <div className="case-card">
        {/* Header */}
        <div className="case-header">
          <div className="case-header__brand">
            <div className="case-header__mark" aria-hidden="true">
              <Briefcase size={26} />
            </div>
            <div>
              <div className="case-header__title-row">
                <h2 className="case-header__title">
                  {isAr ? 'فضاء التبادل والتنسيق بالملف القضائي' : 'Espace d’Échange Sécurisé par Dossier'}
                </h2>
                <span className="case-badge">{isAr ? 'قناة مشفرة' : 'Canal Chiffré'}</span>
              </div>
              <p className="case-header__subtitle">
                {isAr
                  ? 'مراسلة محامي الدفاع المعتمد، إيداع المستندات في الصندوق المشترك ومتابعة مآل الإجراءات'
                  : 'Messagerie sécurisée avec votre avocat, coffre-fort documentaire et suivi direct de la procédure'}
              </p>
            </div>
          </div>
        </div>

        {/* Case Selector Tabs */}
        <div className="case-tabs">
          {cases.map((c) => {
            const isSelected = c.id === activeCaseId;
            return (
              <button
                key={c.id}
                type="button"
                className={`case-tab${isSelected ? ' is-active' : ''}`}
                onClick={() => setActiveCaseId(c.id)}
                title={c.court}
                aria-pressed={isSelected}
              >
                <FolderLock size={15} color={isSelected ? 'var(--legal-gold)' : 'var(--text-faint)'} />
                <span>{c.caseNumber}</span>
                <span className="case-tab__meta">{c.nextHearing}</span>
              </button>
            );
          })}
        </div>

        {/* Active Case Banner */}
        <div className="case-banner">
          <div>
            <div className="case-banner__court">{activeCase.court}</div>
            <h3 className="case-banner__title">{activeCase.title}</h3>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
            <div className="case-banner__meta">
              <div className="case-banner__label">{isAr ? 'الجلسة القادمة' : 'Prochaine audience'}</div>
              <div className="case-banner__value">{activeCase.nextHearing}</div>
            </div>

            <div className="case-banner__lawyer">
              <UserCheck size={14} aria-hidden="true" />
              <span>{activeCase.lawyer.name}</span>
            </div>
          </div>
        </div>

        {/* Sub-Tabs: Messages / Documents / Lawyer */}
        <div className="case-subtabs" role="tablist" aria-label={isAr ? 'أقسام الملف' : 'Sections du dossier'}>
          <button
            type="button"
            role="tab"
            aria-selected={activeSubTab === 'messages'}
            className={`case-subtab${activeSubTab === 'messages' ? ' is-active' : ''}`}
            onClick={() => setActiveSubTab('messages')}
          >
            <MessageSquare size={15} aria-hidden="true" />
            <span>{isAr ? 'مراسلات الملف والمحامي' : 'Messagerie du Dossier'} ({activeCase.messages.length})</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeSubTab === 'documents'}
            className={`case-subtab${activeSubTab === 'documents' ? ' is-active' : ''}`}
            onClick={() => setActiveSubTab('documents')}
          >
            <FolderLock size={15} aria-hidden="true" />
            <span>{isAr ? 'صندوق الوثائق والمستندات' : 'Coffre-fort des Pièces'} ({activeCase.documents.length})</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeSubTab === 'lawyer'}
            className={`case-subtab${activeSubTab === 'lawyer' ? ' is-active' : ''}`}
            onClick={() => setActiveSubTab('lawyer')}
          >
            <UserCheck size={15} aria-hidden="true" />
            <span>{isAr ? 'المحامون والخدمات المرتبطة' : 'Avocat & Démarches Liées'}</span>
          </button>
        </div>

        {/* Tab 1: Messages Thread */}
        {activeSubTab === 'messages' && (
          <div>
            <div className="case-thread">
              {activeCase.messages.map((m) => {
                const isClient = m.senderRole === 'client';
                return (
                  <div
                    key={m.id}
                    className={`case-bubble ${isClient ? 'case-bubble--client' : 'case-bubble--lawyer'}`}
                  >
                    <div className="case-bubble__meta">
                      <span
                        className="case-bubble__name"
                        style={{ color: isClient ? '#e9c98f' : 'var(--primary-accent)' }}
                      >
                        {m.senderName}
                      </span>
                      <span className="case-bubble__time">{m.timestamp}</span>
                    </div>
                    <div dir="auto">{m.content}</div>
                  </div>
                );
              })}
            </div>

            {/* Input message form */}
            <form onSubmit={handleSendMessage} className="case-inputbar">
              <input
                type="text"
                value={newMsgText}
                onChange={(e) => setNewMsgText(e.target.value)}
                placeholder={isAr ? 'اكتب تعليماتك أو استفسارك لمحامي الدفاع في هذا الملف...' : 'Écrire un message ou une consigne à votre avocat pour ce dossier...'}
                aria-label={isAr ? 'نص الرسالة' : 'Texte du message'}
              />
              <button type="submit" className="case-send">
                <span>{isAr ? 'إرسال' : 'Envoyer'}</span>
                <Send size={15} color="#e9c98f" className={isAr ? 'rtl-flip' : undefined} aria-hidden="true" />
              </button>
            </form>
          </div>
        )}

        {/* Tab 2: Documents Vault */}
        {activeSubTab === 'documents' && (
          <div>
            <div className="case-table-wrap">
              <table className="case-table">
                <thead>
                  <tr>
                    <th>{isAr ? 'اسم المستند / الوثيقة' : 'Intitulé de la Pièce'}</th>
                    <th>{isAr ? 'التصنيف' : 'Nature'}</th>
                    <th>{isAr ? 'المودع' : 'Déposé Par'}</th>
                    <th>{isAr ? 'تاريخ الإيداع' : 'Date'}</th>
                    <th>{isAr ? 'الحالة' : 'Statut'}</th>
                    <th>{isAr ? 'إجراء' : 'Action'}</th>
                  </tr>
                </thead>
                <tbody>
                  {activeCase.documents.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <div className="case-table__doc">
                          <FileText size={16} color="var(--primary-accent)" aria-hidden="true" />
                          <span className="case-table__doc-name">{d.name}</span>
                          <span className="case-table__doc-size">({d.size})</span>
                        </div>
                      </td>
                      <td>{d.category}</td>
                      <td>{d.uploadedBy}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{d.date}</td>
                      <td>
                        <span
                          className={`case-status ${
                            d.status === 'served'
                              ? 'case-status--served'
                              : d.status === 'validated'
                                ? 'case-status--validated'
                                : 'case-status--pending'
                          }`}
                        >
                          {d.status === 'served'
                            ? isAr
                              ? 'مبلغ ومقيد'
                              : 'Signifié & Déposé'
                            : d.status === 'validated'
                              ? isAr
                                ? 'معتمد'
                                : 'Validé'
                              : isAr
                                ? 'قيد المراجعة'
                                : 'En attente'}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="case-download"
                          onClick={() => handleDownload(d)}
                          aria-label={
                            isAr ? `تحميل ${d.name}` : `Télécharger ${d.name}`
                          }
                        >
                          <Download size={13} aria-hidden="true" />
                          {isAr ? 'تحميل' : 'Télécharger'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Upload New Document Box */}
            <form onSubmit={handleAddDocument} className="case-upload">
              <Upload size={18} color="var(--primary-accent)" aria-hidden="true" />
              <input
                type="text"
                value={newDocName}
                onChange={(e) => setNewDocName(e.target.value)}
                placeholder={isAr ? 'اسم المستند المراد إرفاقه (مثال: كشف حساب إضافي، محضر معاينة...)' : 'Désignation de la pièce à joindre (ex: Avis bancaire certifié, sommation...)'}
                aria-label={isAr ? 'اسم المستند' : 'Nom de la pièce'}
              />
              <button type="submit" className="case-upload__submit">
                {isAr ? '+ إيداع في الصندوق' : '+ Verser au Dossier'}
              </button>
            </form>
          </div>
        )}

        {/* Tab 3: Lawyer Profile & Linked Steps */}
        {activeSubTab === 'lawyer' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(320px, 100%), 1fr))', gap: 20 }}>
            {/* Lawyer Card */}
            <div style={{
              backgroundColor: 'var(--surface-card)',
              border: '1px solid var(--border-subtle)',
              borderInlineStart: '4px solid var(--legal-gold)',
              borderRadius: 8,
              padding: 20,
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--text-muted)', textTransform: isAr ? 'none' : 'uppercase' }}>
                  {isAr ? 'هيئة الدفاع المعينة' : 'Avocat Titulaire du Dossier'}
                </span>
                <span style={{
                  fontSize: 11,
                  fontWeight: 700,
                  backgroundColor: '#dcfce7',
                  color: 'var(--success)',
                  padding: '2px 8px',
                  borderRadius: 10,
                }}>
                  ● {isAr ? 'متاح للاستشارة' : 'Disponible'}
                </span>
              </div>

              <h4 style={{ fontSize: 17, fontWeight: 800, color: 'var(--primary-navy)', margin: '0 0 4px' }}>
                {activeCase.lawyer.name}
              </h4>
              <div style={{ fontSize: 12.5, color: 'var(--legal-gold)', fontWeight: 600, marginBottom: 14 }}>
                {activeCase.lawyer.barreau}
              </div>

              <div style={{ fontSize: 12.5, color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 16 }}>
                <div><strong>{isAr ? 'الهاتف:' : 'Tél :'}</strong> {activeCase.lawyer.phone}</div>
                <div><strong>{isAr ? 'البريد:' : 'Email :'}</strong> {activeCase.lawyer.email}</div>
              </div>

              <button
                type="button"
                onClick={() => setActiveSubTab('messages')}
                style={{
                  width: '100%',
                  padding: '9px 16px',
                  borderRadius: 6,
                  backgroundColor: 'var(--primary-navy)',
                  color: '#ffffff',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: 'none',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 8,
                }}
              >
                <MessageSquare size={14} color="#e9c98f" aria-hidden="true" />
                <span>{isAr ? 'بدء محادثة مباشرة' : 'Ouvrir un Échange Direct'}</span>
              </button>
            </div>

            {/* Linked Platform Actions */}
            <div style={{
              backgroundColor: 'var(--surface-elevated)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 8,
              padding: 20,
            }}>
              <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary-navy)', margin: '0 0 12px' }}>
                {isAr ? 'الخدمات والعمليات المرتبطة بهذا الملف' : 'Démarches Associées à cette Affaire'}
              </h4>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div
                  onClick={() => onNavigateToTab?.('document')}
                  style={{
                    backgroundColor: 'var(--surface-card)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 6,
                    padding: '10px 14px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--primary-navy)' }}>
                    {isAr ? 'فحص العقد والبنود القانونية (Audit DOC)' : 'Vérifier la conformité du contrat (Audit D.O.C)'}
                  </span>
                  <ArrowRight size={14} color="var(--primary-accent)" className={isAr ? 'rtl-flip' : undefined} aria-hidden="true" />
                </div>

                <div
                  onClick={() => onNavigateToTab?.('efiling')}
                  style={{
                    backgroundColor: 'var(--surface-card)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 6,
                    padding: '10px 14px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--primary-navy)' }}>
                    {isAr ? 'تحميل أو إيداع مقال قضائي تكميلي (E-Filing)' : 'Générer une requête complémentaire (E-Filing)'}
                  </span>
                  <ArrowRight size={14} color="var(--primary-accent)" className={isAr ? 'rtl-flip' : undefined} aria-hidden="true" />
                </div>

                <div
                  onClick={() => onNavigateToTab?.('mediation')}
                  style={{
                    backgroundColor: 'var(--surface-card)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 6,
                    padding: '10px 14px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--primary-navy)' }}>
                    {isAr ? 'عرض حل النزاع ودياً (الوساطة والصلح)' : 'Proposer une conciliation amiable (Médiation)'}
                  </span>
                  <ArrowRight size={14} color="var(--success)" className={isAr ? 'rtl-flip' : undefined} aria-hidden="true" />
                </div>
              </div>
            </div>
          </div>
        )}

        {notice && (
          <div className="case-toast" role="status" aria-live="polite">
            {notice}
          </div>
        )}
      </div>
    </div>
  );
};
