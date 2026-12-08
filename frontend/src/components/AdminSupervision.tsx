import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Handshake,
  RefreshCw,
  ShieldCheck,
  UserPlus,
  Users,
} from 'lucide-react';
import { Language, LawyerOption, MediationListItem, MediationRecord, User } from '../types';
import { api } from '../services/api';
import { RoleBanner } from './RoleBanner';
import { getRoleLabel } from '../utils/roles';

interface AdminSupervisionProps {
  language: Language;
  user: User;
  onOpenAuth: () => void;
}

interface RoleDefinition {
  role: 'citoyen' | 'avocat' | 'admin';
  labelFr: string;
  labelAr: string;
  permissionsFr: string[];
  permissionsAr: string[];
  color: string;
}

const ROLE_MATRIX: RoleDefinition[] = [
  {
    role: 'citoyen',
    labelFr: 'Utilisateur',
    labelAr: 'مستخدم',
    permissionsFr: [
      'Déposer une requête E-Filing',
      'Créer un accord de médiation',
      'Suivre uniquement ses propres dossiers',
    ],
    permissionsAr: [
      'إيداع طلب E-Filing',
      'إنشاء محضر صلح',
      'تتبع ملفاته الخاصة فقط',
    ],
    color: '#1d4ed8',
  },
  {
    role: 'avocat',
    labelFr: 'Avocat',
    labelAr: 'محامٍ',
    permissionsFr: [
      'Accéder aux dossiers qui lui sont assignés',
      'Prendre en charge les dossiers non assignés',
      'Mettre à jour les statuts officiels',
      'Traçabilité automatique de chaque action',
    ],
    permissionsAr: [
      'الولوج إلى الملفات المسندة إليه',
      'تولي الملفات غير المسندة',
      'تحديث الحالات الرسمية',
      'تسجيل تلقائي لكل إجراء',
    ],
    color: '#b45309',
  },
  {
    role: 'admin',
    labelFr: 'Admin',
    labelAr: 'مسؤول',
    permissionsFr: [
      'Superviser tous les dossiers et accords',
      'Affecter les dossiers aux avocats',
      'Contrôler les rôles et permissions',
      'Auditer les journaux de traçabilité',
    ],
    permissionsAr: [
      'الإشراف على جميع الملفات والمحاضر',
      'إسناد الملفات إلى المحامين',
      'مراقبة الأدوار والصلاحيات',
      'تدقيق سجلات التتبع',
    ],
    color: '#6d28d9',
  },
];

export const AdminSupervision: React.FC<AdminSupervisionProps> = ({ language, user, onOpenAuth }) => {
  const isAr = language === 'ar';

  const [efilings, setEfilings] = useState<any[]>([]);
  const [mediations, setMediations] = useState<MediationListItem[]>([]);
  const [lawyers, setLawyers] = useState<LawyerOption[]>([]);
  const [assignmentDraft, setAssignmentDraft] = useState<Record<string, string>>({});
  const [assigningKey, setAssigningKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [efilingTrace, setEfilingTrace] = useState<any | null>(null);
  const [mediationTrace, setMediationTrace] = useState<MediationRecord | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cases, agreements, lawyerOptions] = await Promise.all([
        api.listEFiling(),
        api.listMediation(),
        api.listLawyers(),
      ]);
      setEfilings(cases || []);
      setMediations(agreements || []);
      setLawyers(lawyerOptions || []);
    } catch {
      setError(
        isAr
          ? 'تعذر تحميل بيانات الإشراف.'
          : 'Impossible de charger les données de supervision.',
      );
    } finally {
      setLoading(false);
    }
  }, [isAr]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const toggleEfiling = async (reference: string) => {
    if (expanded === `efiling:${reference}`) {
      setExpanded(null);
      setEfilingTrace(null);
      return;
    }
    setExpanded(`efiling:${reference}`);
    setMediationTrace(null);
    try {
      setEfilingTrace(await api.getEFiling(reference));
    } catch {
      setEfilingTrace(null);
    }
  };

  const toggleMediation = async (reference: string) => {
    if (expanded === `mediation:${reference}`) {
      setExpanded(null);
      setMediationTrace(null);
      return;
    }
    setExpanded(`mediation:${reference}`);
    setEfilingTrace(null);
    try {
      setMediationTrace(await api.getMediation(reference));
    } catch {
      setMediationTrace(null);
    }
  };

  const handleAssign = async (
    kind: 'efiling' | 'mediation',
    reference: string,
    currentLawyerId?: string | null,
  ) => {
    const key = `${kind}:${reference}`;
    const nextLawyer = assignmentDraft[key] ?? currentLawyerId ?? '';
    setAssigningKey(key);
    setError(null);
    try {
      if (kind === 'efiling') {
        await api.assignEFiling(reference, nextLawyer || null);
      } else {
        await api.assignMediation(reference, nextLawyer || null);
      }
      await loadAll();
      if (expanded === key) {
        if (kind === 'efiling') {
          setEfilingTrace(await api.getEFiling(reference));
        } else {
          setMediationTrace(await api.getMediation(reference));
        }
      }
      setAssignmentDraft((prev) => {
        const copy = { ...prev };
        delete copy[key];
        return copy;
      });
    } catch {
      setError(
        isAr
          ? 'تعذر تحديث إسناد الملف. تحقق من صلاحياتك.'
          : "Impossible de mettre à jour l'affectation. Vérifiez vos permissions.",
      );
    } finally {
      setAssigningKey(null);
    }
  };

  const statusColor = (status: string) =>
    status === 'Homologué' || status === 'closed' || status === 'decided'
      ? '#047857'
      : status === 'Rejeté'
        ? '#b91c1c'
        : '#b45309';

  const formatEFilingStatus = (value: string) => {
    const fr: Record<string, string> = {
      submitted: 'Déposé',
      registered: 'Enregistré',
      notified: 'Notifié',
      heard: 'Audience tenue',
      decided: 'Décidé',
      closed: 'Clôturé',
    };
    const ar: Record<string, string> = {
      submitted: 'مودع',
      registered: 'مسجل بكتابة الضبط',
      notified: 'تم التبليغ',
      heard: 'تمت الجلسة',
      decided: 'صدر الحكم',
      closed: 'مغلق',
    };
    return (isAr ? ar : fr)[value] || value;
  };

  const formatMediationStatus = (value: string) => {
    if (!isAr) return value;
    if (value === "Accord signé / En attente d'homologation") {
      return 'اتفاق موقّع / في انتظار المصادقة';
    }
    if (value === 'Homologué') return 'مصادق عليه';
    if (value === 'Rejeté') return 'مرفوض';
    return value;
  };

  return (
    <div style={{ maxWidth: 1140, margin: '24px auto', padding: '0 16px' }}>
      <RoleBanner user={user} language={language} context="tracking" />

      <div style={{
        backgroundColor: '#ffffff',
        borderRadius: 12,
        border: '1px solid var(--border-subtle)',
        boxShadow: '0 4px 16px rgba(0,0,0,0.04)',
        padding: 28,
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12,
          flexWrap: 'wrap',
          borderBottom: '2px solid var(--border-subtle)',
          paddingBottom: 18,
          marginBottom: 22,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              backgroundColor: '#6d28d9',
              color: '#ffffff',
              padding: 10,
              borderRadius: 8,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              <ShieldCheck size={24} />
            </div>
            <div>
              <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)', margin: 0 }}>
                {isAr ? 'لوحة الإشراف الإداري' : 'Panneau de Supervision Admin'}
              </h2>
              <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                {isAr
                  ? 'جميع الملفات والمحاضر والأدوار في مكان واحد.'
                  : 'Tous les dossiers, accords et rôles au même endroit.'}
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              onClick={loadAll}
              disabled={loading}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                padding: '7px 12px',
                borderRadius: 6,
                border: '1px solid #cbd5e1',
                backgroundColor: '#ffffff',
                color: 'var(--primary-navy)',
                fontSize: 12.5,
                fontWeight: 600,
                cursor: loading ? 'wait' : 'pointer',
              }}
            >
              <RefreshCw size={14} className={loading ? 'spin' : undefined} />
              <span>{isAr ? 'تحديث' : 'Rafraîchir'}</span>
            </button>
            <button
              type="button"
              onClick={onOpenAuth}
              style={{
                padding: '7px 12px',
                borderRadius: 6,
                border: 'none',
                backgroundColor: 'var(--primary-navy)',
                color: '#ffffff',
                fontSize: 12.5,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              {isAr ? 'تبديل الدور (تجريبي)' : 'Changer de rôle (démo)'}
            </button>
          </div>
        </div>

        {error && (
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
            <span>{error}</span>
          </div>
        )}

        {/* KPI row */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
          gap: 12,
          marginBottom: 24,
        }}>
          {[
            {
              labelFr: 'Dossiers E-Filing',
              labelAr: 'ملفات E-Filing',
              value: efilings.length,
              color: '#1d4ed8',
              Icon: FileText,
            },
            {
              labelFr: 'Accords de médiation',
              labelAr: 'محاضر الصلح',
              value: mediations.length,
              color: '#059669',
              Icon: Handshake,
            },
            {
              labelFr: 'Rôles supervisés',
              labelAr: 'الأدوار المشرفة',
              value: ROLE_MATRIX.length,
              color: '#6d28d9',
              Icon: Users,
            },
          ].map(({ labelFr, labelAr, value, color, Icon }) => (
            <div
              key={labelFr}
              style={{
                border: '1px solid #e2e8f0',
                borderInlineStart: `4px solid ${color}`,
                borderRadius: 8,
                backgroundColor: '#f8fafc',
                padding: 14,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#64748b', fontSize: 11.5, fontWeight: 600 }}>
                <Icon size={14} color={color} />
                <span>{isAr ? labelAr : labelFr}</span>
              </div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a', marginTop: 4 }}>{value}</div>
            </div>
          ))}
        </div>

        {/* Role matrix */}
        <h3 style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 12 }}>
          {isAr ? 'مصفوفة الأدوار والصلاحيات' : 'Matrice des rôles et permissions'}
        </h3>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
          gap: 12,
          marginBottom: 26,
        }}>
          {ROLE_MATRIX.map((entry) => {
            const isCurrent = user.role === entry.role || (entry.role === 'avocat' && user.role === 'juriste');
            return (
              <div
                key={entry.role}
                style={{
                  border: isCurrent ? `2px solid ${entry.color}` : '1px solid #e2e8f0',
                  borderRadius: 8,
                  backgroundColor: isCurrent ? '#fffbeb' : '#ffffff',
                  padding: 14,
                  textAlign: 'start',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                  <span style={{ fontSize: 14, fontWeight: 800, color: entry.color }}>
                    {isAr ? entry.labelAr : entry.labelFr}
                  </span>
                  {isCurrent && (
                    <span style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 4,
                      fontSize: 10.5,
                      fontWeight: 700,
                      color: '#047857',
                      backgroundColor: '#ecfdf5',
                      border: '1px solid #a7f3d0',
                      borderRadius: 999,
                      padding: '2px 8px',
                    }}>
                      <CheckCircle2 size={11} />
                      {isAr ? 'دورك الحالي' : 'Rôle actuel'}
                    </span>
                  )}
                </div>
                <ul style={{ margin: '8px 0 0', paddingInlineStart: 18, fontSize: 12, color: '#475569', lineHeight: 1.55 }}>
                  {(isAr ? entry.permissionsAr : entry.permissionsFr).map((p) => (
                    <li key={p}>{p}</li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>

        {/* E-Filing supervision */}
        <section style={{ marginBottom: 26 }}>
          <h3 style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
            <FileText size={16} color="#1d4ed8" />
            <span>{isAr ? 'جميع ملفات E-Filing' : 'Tous les dossiers E-Filing'} ({efilings.length})</span>
          </h3>
          {efilings.length === 0 ? (
            <div style={{ padding: 16, textAlign: 'center', color: '#64748b', fontSize: 12.5, border: '1px dashed #cbd5e1', borderRadius: 8 }}>
              {isAr ? 'لا توجد ملفات.' : 'Aucun dossier.'}
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {efilings.map((c) => (
                <div key={c.reference} style={{ border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#ffffff' }}>
                  <button
                    type="button"
                    onClick={() => toggleEfiling(c.reference)}
                    style={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      padding: 12,
                      background: 'none',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'start',
                    }}
                  >
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>{c.reference}</div>
                      <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>{c.claim_subject}</div>
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 600, color: statusColor(c.status), whiteSpace: 'nowrap' }}>
                      {formatEFilingStatus(c.status)}
                    </span>
                  </button>
                  {expanded === `efiling:${c.reference}` && (
                    <div style={{ borderTop: '1px solid #e2e8f0', padding: '10px 14px', backgroundColor: '#f8fafc' }}>
                      {efilingTrace ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                          <div style={{ fontSize: 12, color: '#64748b' }}>
                            <strong>{isAr ? 'المحكمة:' : 'Tribunal :'}</strong> {efilingTrace.city} • {efilingTrace.court_type}
                          </div>
                          {(efilingTrace.traces || []).map((t: any, i: number) => (
                            <div key={i} style={{ borderInlineStart: '3px solid #1d4ed8', paddingInlineStart: 10 }}>
                              <div style={{ fontSize: 11, color: '#64748b' }}>{new Date(t.created_at).toLocaleString(isAr ? 'ar-MA' : 'fr-FR')}</div>
                              <div style={{ fontSize: 12.5, fontWeight: 600 }}>{t.event}</div>
                              <div style={{ fontSize: 12, color: '#334155' }}>{formatEFilingStatus(t.status)}</div>
                              {t.details && <div style={{ fontSize: 11.5, color: '#64748b' }}>{t.details}</div>}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div style={{ fontSize: 12, color: '#64748b' }}>{isAr ? 'جاري التحميل…' : 'Chargement…'}</div>
                      )}
                      <div style={{
                        marginTop: 12,
                        paddingTop: 10,
                        borderTop: '1px dashed #cbd5e1',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 8,
                        flexWrap: 'wrap',
                      }}>
                        <UserPlus size={14} color="#1d4ed8" />
                        <span style={{ fontSize: 11.5, color: '#475569', fontWeight: 600 }}>
                          {isAr ? 'المحامي المكلف:' : 'Avocat assigné :'}{' '}
                          {c.assigned_lawyer_id || (isAr ? 'غير مكلف' : 'non assigné')}
                        </span>
                        <select
                          aria-label={isAr ? 'اختيار محامٍ' : 'Choisir un avocat'}
                          value={assignmentDraft[`efiling:${c.reference}`] ?? c.assigned_lawyer_id ?? ''}
                          onChange={(e) =>
                            setAssignmentDraft((prev) => ({
                              ...prev,
                              [`efiling:${c.reference}`]: e.target.value,
                            }))
                          }
                          style={{
                            fontSize: 12,
                            padding: '4px 8px',
                            borderRadius: 6,
                            border: '1px solid #cbd5e1',
                            backgroundColor: '#ffffff',
                          }}
                        >
                          <option value="">{isAr ? '— غير مكلف —' : '— Non assigné —'}</option>
                          {lawyers.map((l) => (
                            <option key={l.user_id} value={l.user_id}>
                              {l.email}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={() => handleAssign('efiling', c.reference, c.assigned_lawyer_id)}
                          disabled={assigningKey === `efiling:${c.reference}`}
                          style={{
                            fontSize: 12,
                            fontWeight: 600,
                            padding: '4px 10px',
                            borderRadius: 6,
                            border: 'none',
                            backgroundColor: '#1d4ed8',
                            color: '#ffffff',
                            cursor: 'pointer',
                            opacity: assigningKey === `efiling:${c.reference}` ? 0.6 : 1,
                          }}
                        >
                          {assigningKey === `efiling:${c.reference}`
                            ? '…'
                            : isAr
                              ? 'إسناد'
                              : 'Assigner'}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Mediation supervision */}
        <section>
          <h3 style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Handshake size={16} color="#059669" />
            <span>{isAr ? 'جميع محاضر الصلح' : 'Tous les accords de médiation'} ({mediations.length})</span>
          </h3>
          {mediations.length === 0 ? (
            <div style={{ padding: 16, textAlign: 'center', color: '#64748b', fontSize: 12.5, border: '1px dashed #cbd5e1', borderRadius: 8 }}>
              {isAr ? 'لا توجد محاضر صلح.' : 'Aucun accord de médiation.'}
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {mediations.map((m) => (
                <div key={m.reference} style={{ border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#ffffff' }}>
                  <button
                    type="button"
                    onClick={() => toggleMediation(m.reference)}
                    style={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      padding: 12,
                      background: 'none',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'start',
                    }}
                  >
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>{m.reference}</div>
                      <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>
                        {m.party_one_name} ↔ {m.party_two_name} • {m.dispute_subject}
                      </div>
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 600, color: statusColor(m.status), whiteSpace: 'nowrap' }}>
                      {formatMediationStatus(m.status)}
                    </span>
                  </button>
                  {expanded === `mediation:${m.reference}` && (
                    <div style={{ borderTop: '1px solid #e2e8f0', padding: '10px 14px', backgroundColor: '#f8fafc' }}>
                      {mediationTrace ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                          <div style={{ fontSize: 12, color: '#64748b' }}>
                            <strong>{isAr ? 'الوسيط:' : 'Médiateur :'}</strong> {mediationTrace.mediator_name}
                            {mediationTrace.amount != null
                              ? ` • ${mediationTrace.amount.toLocaleString(isAr ? 'ar-MA' : 'fr-FR')} MAD`
                              : ''}
                          </div>
                          {(mediationTrace.traces || []).map((t, i) => (
                            <div key={t.id || i} style={{ borderInlineStart: '3px solid #059669', paddingInlineStart: 10 }}>
                              <div style={{ fontSize: 11, color: '#64748b' }}>{new Date(t.created_at).toLocaleString(isAr ? 'ar-MA' : 'fr-FR')}</div>
                              <div style={{ fontSize: 12.5, fontWeight: 600 }}>{t.event}</div>
                              <div style={{ fontSize: 12, color: '#334155' }}>{formatMediationStatus(t.status)}</div>
                              {t.details && <div style={{ fontSize: 11.5, color: '#64748b' }}>{t.details}</div>}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div style={{ fontSize: 12, color: '#64748b' }}>{isAr ? 'جاري التحميل…' : 'Chargement…'}</div>
                      )}
                      <div style={{
                        marginTop: 12,
                        paddingTop: 10,
                        borderTop: '1px dashed #cbd5e1',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 8,
                        flexWrap: 'wrap',
                      }}>
                        <UserPlus size={14} color="#059669" />
                        <span style={{ fontSize: 11.5, color: '#475569', fontWeight: 600 }}>
                          {isAr ? 'المحامي المكلف:' : 'Avocat assigné :'}{' '}
                          {m.assigned_lawyer_id || (isAr ? 'غير مكلف' : 'non assigné')}
                        </span>
                        <select
                          aria-label={isAr ? 'اختيار محامٍ' : 'Choisir un avocat'}
                          value={assignmentDraft[`mediation:${m.reference}`] ?? m.assigned_lawyer_id ?? ''}
                          onChange={(e) =>
                            setAssignmentDraft((prev) => ({
                              ...prev,
                              [`mediation:${m.reference}`]: e.target.value,
                            }))
                          }
                          style={{
                            fontSize: 12,
                            padding: '4px 8px',
                            borderRadius: 6,
                            border: '1px solid #cbd5e1',
                            backgroundColor: '#ffffff',
                          }}
                        >
                          <option value="">{isAr ? '— غير مكلف —' : '— Non assigné —'}</option>
                          {lawyers.map((l) => (
                            <option key={l.user_id} value={l.user_id}>
                              {l.email}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={() => handleAssign('mediation', m.reference, m.assigned_lawyer_id)}
                          disabled={assigningKey === `mediation:${m.reference}`}
                          style={{
                            fontSize: 12,
                            fontWeight: 600,
                            padding: '4px 10px',
                            borderRadius: 6,
                            border: 'none',
                            backgroundColor: '#059669',
                            color: '#ffffff',
                            cursor: 'pointer',
                            opacity: assigningKey === `mediation:${m.reference}` ? 0.6 : 1,
                          }}
                        >
                          {assigningKey === `mediation:${m.reference}`
                            ? '…'
                            : isAr
                              ? 'إسناد'
                              : 'Assigner'}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        <div style={{
          marginTop: 22,
          padding: '10px 14px',
          borderRadius: 8,
          border: '1px solid #ddd6fe',
          backgroundColor: '#f5f3ff',
          color: '#4c1d95',
          fontSize: 12,
        }}>
          {isAr
            ? `أنت متصل بصفة ${getRoleLabel(user.role, language)}. جميع التحديثات الحساسة يتم التحقق منها من طرف الخادم.`
            : `Vous êtes connecté en tant que ${getRoleLabel(user.role, language)}. Toutes les mutations sensibles sont vérifiées côté API.`}
        </div>
      </div>
    </div>
  );
};
