import { canManageDossiers } from '../utils/roles';
import React, { useState, useEffect } from 'react';
import { ShieldCheck, Check, X, Edit3, AlertCircle, RefreshCw, Clock, UserCheck } from 'lucide-react';
import { PendingReview, Language, User } from '../types';
import { api } from '../services/api';

interface JuristPortalProps {
  language: Language;
  user: User | null;
  onOpenAuth: () => void;
}

export const JuristPortal: React.FC<JuristPortalProps> = ({ language, user, onOpenAuth }) => {
  const isAr = language === 'ar';

  const [reviews, setReviews] = useState<PendingReview[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedReview, setSelectedReview] = useState<PendingReview | null>(null);
  const [juristComment, setJuristComment] = useState('');
  const [modifiedAnswer, setModifiedAnswer] = useState('');
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchReviews = async () => {
    if (!user || !canManageDossiers(user.role)) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.getPendingReviews();
      setReviews(data);
      if (data.length > 0 && !selectedReview) {
        setSelectedReview(data[0]);
        setModifiedAnswer(data[0].candidate_answer);
      }
    } catch {
      setError(
        isAr
          ? 'تعذر تحميل الملفات قيد المراجعة. يرجى المحاولة مرة أخرى.'
          : 'Impossible de charger les dossiers en attente. Veuillez réessayer.',
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReviews();
  }, [user]);

  const handleDecision = async (decision: 'approved' | 'rejected' | 'modified') => {
    if (!selectedReview) return;
    if (!juristComment.trim()) {
      setError(isAr ? 'يرجى كتابة تعليق توجيهي من قبل الفقيه/المختص.' : 'Veuillez saisir un commentaire justificatif.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      await api.submitReviewDecision(
        selectedReview.review_id,
        decision,
        juristComment,
        decision === 'modified' ? modifiedAnswer : undefined
      );
      setActionSuccess(
        isAr
          ? `تم تسجيل قرار (${decision}) بنجاح للملف ${selectedReview.review_id}`
          : `Décision '${decision}' validée avec succès pour le dossier ${selectedReview.review_id}`
      );
      setJuristComment('');
      // Remove from pending
      setReviews((prev) => prev.filter((r) => r.review_id !== selectedReview.review_id));
      setSelectedReview(null);
    } catch {
      setError(
        isAr
          ? 'تعذر تسجيل القرار. يرجى المحاولة مرة أخرى.'
          : "Impossible d'enregistrer la décision. Veuillez réessayer.",
      );
    } finally {
      setLoading(false);
    }
  };

  if (!user || !canManageDossiers(user.role)) {
    return (
      <div style={{
        maxWidth: 600,
        margin: '60px auto',
        padding: 32,
        backgroundColor: '#ffffff',
        borderRadius: 12,
        border: '1px solid #e2e8f0',
        textAlign: 'center',
        boxShadow: '0 4px 12px rgba(0,0,0,0.05)',
      }}>
        <ShieldCheck size={48} color="var(--legal-gold)" style={{ margin: '0 auto 16px' }} />
        <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 8 }}>
          {isAr ? 'بوابة الفقهاء والمشرفين القانونيين (HITL)' : 'Portail Réservé aux Juristes Assermentés'}
        </h2>
        <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 20 }}>
          {isAr
            ? 'يتطلب هذا القسم تسجيل الدخول بحساب خبير قانوني للتحقق من الاستشارات المعقدة واعتمادها.'
            : 'Ce module nécessite une authentification en tant que juriste certifié pour auditer et valider les réponses à faible indice de certitude.'}
        </p>
        <button
          onClick={onOpenAuth}
          style={{
            backgroundColor: 'var(--primary-navy)',
            color: '#fff',
            padding: '10px 24px',
            borderRadius: 6,
            fontWeight: 600,
            fontSize: 13,
          }}
        >
          {isAr ? 'تسجيل الدخول كخبير قانوني' : 'Se connecter en tant que Juriste'}
        </button>
      </div>
    );
  }

  return (
    <div style={{
      maxWidth: 1140,
      margin: '24px auto',
      padding: '0 16px',
    }}>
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
          paddingBottom: 16,
          marginBottom: 24,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ backgroundColor: 'var(--primary-accent)', color: '#fff', padding: 10, borderRadius: 8 }}>
              <ShieldCheck size={26} />
            </div>
            <div>
              <h2 style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary-navy)' }}>
                {isAr ? 'بوابة التحقق البشري من الفتوى القانونية (HITL)' : 'Portail de Revue Juridique Human-in-the-Loop (HITL)'}
              </h2>
              <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                {isAr ? 'فحص ومراجعة الاستشارات الموسومة من طرف وكيل التدقيق' : 'Examen des consultations suspendues par le Reflection Agent'}
              </p>
            </div>
          </div>
          <button
            onClick={fetchReviews}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              fontSize: 12,
              fontWeight: 600,
              padding: '6px 12px',
              borderRadius: 6,
              backgroundColor: '#f1f5f9',
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            <span>{isAr ? 'تحديث القائمة' : 'Rafraîchir'}</span>
          </button>
        </div>

        {actionSuccess && (
          <div style={{
            backgroundColor: '#ecfdf5',
            color: '#065f46',
            padding: '12px 16px',
            borderRadius: 8,
            marginBottom: 20,
            fontSize: 13,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}>
            <UserCheck size={16} />
            <span>{actionSuccess}</span>
          </div>
        )}

        {/* Layout */}
        <div className="review-layout">
          {/* List of pending requests */}
          <div style={{ borderRight: isAr ? 'none' : '1px solid #e2e8f0', borderLeft: isAr ? '1px solid #e2e8f0' : 'none', paddingRight: isAr ? 0 : 16, paddingLeft: isAr ? 16 : 0 }}>
            <h3 style={{ fontSize: 13, fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: 12 }}>
              {isAr ? `الطلبات العالقة (${reviews.length})` : `Dossiers en attente (${reviews.length})`}
            </h3>

            {reviews.length === 0 ? (
              <p style={{ fontSize: 13, color: 'var(--text-muted)', fontStyle: 'italic', padding: 20, textAlign: 'center' }}>
                {isAr ? 'لا توجد طلبات عالقة حالياً.' : 'Aucun dossier en attente de validation.'}
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {reviews.map((r) => {
                  const isSel = selectedReview?.review_id === r.review_id;
                  return (
                    <div
                      key={r.review_id}
                      onClick={() => {
                        setSelectedReview(r);
                        setModifiedAnswer(r.candidate_answer);
                      }}
                      style={{
                        padding: 12,
                        borderRadius: 8,
                        backgroundColor: isSel ? '#eff6ff' : '#f8fafc',
                        border: isSel ? '1px solid #93c5fd' : '1px solid #e2e8f0',
                        cursor: 'pointer',
                        transition: 'all 0.2s',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                        <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--primary-accent)' }}>
                          {r.review_id}
                        </span>
                        <span style={{ fontSize: 10, color: '#dc2626', fontWeight: 600 }}>
                          {(r.confidence * 100).toFixed(0)}% certitude
                        </span>
                      </div>
                      <p style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', lineClamp: 2 }}>
                        {r.question}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Review Panel */}
          {selectedReview ? (
            <div>
              <div style={{
                backgroundColor: '#f8fafc',
                padding: 16,
                borderRadius: 8,
                border: '1px solid #e2e8f0',
                marginBottom: 20,
              }}>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600 }}>
                  {isAr ? 'السؤال المطروح من المواطن :' : 'Question du Citoyen :'}
                </span>
                <p style={{ fontSize: 15, fontWeight: 700, color: 'var(--primary-navy)', marginTop: 4 }}>
                  {selectedReview.question}
                </p>
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>
                  {isAr ? 'الجواب المقترح من الذكاء الاصطناعي (قابل للتعديل من Juriste) :' : "Réponse candidate générée par l'IA (modifiable) :"}
                </label>
                <textarea
                  value={modifiedAnswer}
                  onChange={(e) => setModifiedAnswer(e.target.value)}
                  rows={6}
                  style={{
                    width: '100%',
                    padding: 12,
                    borderRadius: 8,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    lineHeight: 1.6,
                  }}
                />
              </div>

              <div style={{ marginBottom: 24 }}>
                <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6 }}>
                  {isAr ? 'تعليق السند القانوني / الفتوى :' : 'Avis juridique officiel & Référence au Bulletin Officiel :'}
                </label>
                <input
                  type="text"
                  value={juristComment}
                  onChange={(e) => setJuristComment(e.target.value)}
                  placeholder={
                    isAr
                      ? 'مثال: تم التأكد بموجب المادة 175 من مدونة الأسرة والمنشور الوزاري رقم...'
                      : 'Ex: Conforme à la décision de la Cour de Cassation et au BO n° 5184...'
                  }
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    borderRadius: 6,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                  }}
                />
              </div>

              {/* Jurist Decision Buttons */}
              <div className="review-actions">
                <button
                  onClick={() => handleDecision('approved')}
                  disabled={loading}
                  style={{
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 6,
                    backgroundColor: 'var(--legal-emerald)',
                    color: '#fff',
                    padding: '10px 16px',
                    borderRadius: 6,
                    fontWeight: 600,
                    fontSize: 13,
                  }}
                >
                  <Check size={16} />
                  <span>{isAr ? 'اعتماد ونشر الجواب' : 'Approuver la Réponse'}</span>
                </button>

                <button
                  onClick={() => handleDecision('modified')}
                  disabled={loading}
                  style={{
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 6,
                    backgroundColor: 'var(--legal-gold)',
                    color: '#fff',
                    padding: '10px 16px',
                    borderRadius: 6,
                    fontWeight: 600,
                    fontSize: 13,
                  }}
                >
                  <Edit3 size={16} />
                  <span>{isAr ? 'نشر الجواب المعدل' : 'Publier avec Modifications'}</span>
                </button>

                <button
                  onClick={() => handleDecision('rejected')}
                  disabled={loading}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6,
                    backgroundColor: '#fee2e2',
                    color: '#b91c1c',
                    padding: '10px 16px',
                    borderRadius: 6,
                    fontWeight: 600,
                    fontSize: 13,
                  }}
                >
                  <X size={16} />
                  <span>{isAr ? 'رفض' : 'Rejeter'}</span>
                </button>
              </div>
            </div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
              {isAr ? 'اختر طلباً من القائمة لمراجعته' : 'Sélectionnez un dossier à auditer'}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
