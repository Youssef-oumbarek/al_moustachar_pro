import React, { useState } from 'react';
import { X, Lock, Mail, Shield, ShieldCheck, User } from 'lucide-react';
import { api } from '../services/api';
import { User as UserType, Language } from '../types';

interface AuthModalProps {
  initialRegister?: boolean;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (user: UserType, registered?: boolean) => void;
  language: Language;
}

type DemoRole = 'citoyen' | 'avocat' | 'admin';

const DEMO_ACCOUNTS: Partial<Record<DemoRole, { email: string; password: string }>> =
  import.meta.env.DEV || import.meta.env.MODE === 'demo' ? {
  citoyen: { email: 'citoyen@almoustachar.ma', password: 'Password123!' },
  avocat: { email: 'avocat@almoustachar.ma', password: 'Avocat2026!' },
  admin: { email: 'admin@almoustachar.ma', password: 'Admin2026!' },
} : {};

export const AuthModal: React.FC<AuthModalProps> = ({ initialRegister=false, isOpen, onClose, onSuccess, language }) => {
  const isAr = language === 'ar';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [quickRole, setQuickRole] = useState<DemoRole | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [registering, setRegistering] = useState(initialRegister);
  const [fullName, setFullName] = useState('');
  const [confirmation, setConfirmation] = useState('');
  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (registering && [...password].length < 8) {
      setError(isAr ? 'يجب أن تتكون كلمة المرور من 8 أحرف على الأقل.' : 'Le mot de passe doit contenir au moins 8 caractères.');
      return;
    }
    if (registering && password !== confirmation) {
      setError(isAr ? 'كلمتا المرور غير متطابقتين.' : 'Les mots de passe ne correspondent pas.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const u = registering
        ? await api.register(fullName, email, password, language)
        : await api.login(email, password);
      localStorage.setItem('almoustachar_token', u.token);
      onSuccess(u, registering);
      setPassword('');
      setConfirmation('');
      setRegistering(false);
      onClose();
    } catch (failure) {
      if (registering) {
        const code = failure instanceof Error ? failure.message : '';
        setError(code === '409'
          ? (isAr ? 'هذا البريد الإلكتروني مستخدم بالفعل.' : 'Cette adresse e-mail est déjà utilisée.')
          : code === '422'
            ? (isAr ? 'يرجى التحقق من البيانات المدخلة.' : 'Vérifiez les champs du formulaire.')
            : (isAr ? 'تعذر إنشاء الحساب.' : 'Impossible de créer le compte.'));
        return;
      }
      setError(
        isAr
          ? 'تعذر تسجيل الدخول. يرجى التحقق من البريد الإلكتروني وكلمة المرور.'
          : 'Connexion impossible. Vérifiez votre adresse e-mail et votre mot de passe.',
      );
    } finally {
      setLoading(false);
    }
  };

  const handleQuickLogin = async (role: DemoRole) => {
    const account = DEMO_ACCOUNTS[role];
    if (!account) return;
    setLoading(true);
    setQuickRole(role);
    setError(null);
    try {
      const u = await api.login(account.email, account.password);
      localStorage.setItem('almoustachar_token', u.token);
      onSuccess(u);
      onClose();
    } catch {
      setError(
        isAr
          ? 'تعذر تبديل الدور التجريبي. يرجى إعادة المحاولة.'
          : 'Impossible de changer de rôle de démonstration. Veuillez réessayer.',
      );
    } finally {
      setLoading(false);
      setQuickRole(null);
    }
  };

  const quickRoles: Array<{
    id: DemoRole;
    label: string;
    Icon: typeof User;
    color: string;
  }> = [
    { id: 'citoyen', label: isAr ? 'مستخدم' : 'Utilisateur', Icon: User, color: '#1d4ed8' },
    { id: 'avocat', label: isAr ? 'محامٍ' : 'Avocat', Icon: Shield, color: '#b45309' },
    { id: 'admin', label: isAr ? 'مسؤول' : 'Admin', Icon: ShieldCheck, color: '#6d28d9' },
  ];

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(15, 23, 42, 0.65)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 100,
      backdropFilter: 'blur(4px)',
    }}>
      <div className="animate-fade-in" dir={isAr ? 'rtl' : 'ltr'} style={{
        backgroundColor: '#ffffff',
        borderRadius: 12,
        width: '100%',
        maxWidth: 440,
        padding: 28,
        boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
        position: 'relative',
        maxHeight: '95vh',
        overflowY: 'auto',
      }}>
        {/* Close */}
        <button
          onClick={onClose}
          style={{ position: 'absolute', top: 16, right: 16, color: '#94a3b8' }}
        >
          <X size={20} />
        </button>

        <h3 style={{ fontSize: 18, fontWeight: 700, color: 'var(--primary-navy)', marginBottom: 6 }}>
          {isAr ? 'تسجيل الدخول إلى المستشار' : 'Connexion à AL-MOUSTACHAR'}
        </h3>
        <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 20 }}>
          {isAr
            ? 'الولوج إلى السجلات وحفظ الاستشارات وبوابة التحقق'
            : "Accédez à l'historique et au portail d'audit certifié"}
        </p>

        {(import.meta.env.DEV || import.meta.env.MODE === 'demo') && <details><summary>{isAr ? "ولوج تجريبي سريع" : "Accès rapide Démo / Soutenance"}</summary>
        {/* Quick role switch for local/demo mode — real JWT issued by the API */}
        <div style={{
          backgroundColor: '#f8fafc',
          padding: 10,
          borderRadius: 8,
          marginBottom: 16,
          border: '1px solid #e2e8f0',
        }}>
          <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            {isAr ? 'تبديل الدور (وضع تجريبي) :' : 'Changer de rôle (démo) :'}
          </span>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 8, marginTop: 6 }}>
            {quickRoles.map(({ id, label, Icon, color }) => (
              <button
                key={id}
                type="button"
                onClick={() => handleQuickLogin(id)}
                disabled={loading}
                style={{
                  fontSize: 12,
                  fontWeight: 600,
                  backgroundColor: quickRole === id ? '#eff6ff' : '#ffffff',
                  border: `1px solid ${quickRole === id ? color : '#cbd5e1'}`,
                  padding: '7px 8px',
                  borderRadius: 4,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 5,
                  cursor: loading ? 'wait' : 'pointer',
                  opacity: loading && quickRole !== id ? 0.6 : 1,
                }}
              >
                <Icon size={13} color={color} />
                <span>{quickRole === id && loading ? '…' : label}</span>
              </button>
            ))}
          </div>
          <div style={{ fontSize: 10.5, color: '#64748b', marginTop: 6, lineHeight: 1.4 }}>
            {isAr
              ? 'يتم إصدار رمز JWT حقيقي لكل دور؛ تبقى الصلاحيات مفروضة من الخادم.'
              : 'Chaque choix obtient un JWT réel ; les permissions restent vérifiées par l’API.'}
          </div>
        </div>

        </details>}
        {error && (
          <div style={{
            backgroundColor: '#fee2e2',
            color: '#b91c1c',
            padding: '10px 14px',
            borderRadius: 6,
            marginBottom: 14,
            fontSize: 12,
          }}>
            {error}
          </div>
        )}

        <button type="button" disabled={loading} onClick={() => {
          setRegistering(!registering);
          setError(null);
          setPassword('');
          setConfirmation('');
        }} style={{ marginBottom: 14, textDecoration: 'underline' }}>
          {registering ? (isAr ? 'تسجيل الدخول' : 'Se connecter') : (isAr ? 'إنشاء حساب' : 'Créer un compte')}
        </button>
        <form onSubmit={handleSubmit}>
          {registering && (
            <label style={{ display: 'block', marginBottom: 14 }}>
              {isAr ? 'الاسم الكامل' : 'Nom complet'}
              <input required autoComplete="name" maxLength={150} value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                style={{ display: 'block', width: '100%', border: '1px solid #cbd5e1', padding: 8, borderRadius: 6 }} />
            </label>
          )}
          <div style={{ marginBottom: 14 }}>
            <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
              Email
            </label>
            <div style={{ display: 'flex', alignItems: 'center', border: '1px solid #cbd5e1', borderRadius: 6, padding: '0 10px' }}>
              <Mail size={16} color="#94a3b8" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="nom@almoustachar.ma"
                style={{ width: '100%', padding: '8px 10px', border: 'none', outline: 'none', fontSize: 13 }}
              />
            </div>
          </div>

          <div style={{ marginBottom: 20 }}>
            <label style={{ display: 'block', fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
              {isAr ? 'كلمة المرور' : 'Mot de passe'}
            </label>
            <div style={{ display: 'flex', alignItems: 'center', border: '1px solid #cbd5e1', borderRadius: 6, padding: '0 10px' }}>
              <Lock size={16} color="#94a3b8" />
              <input
                type="password"
                autoComplete={registering ? 'new-password' : 'current-password'}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                style={{ width: '100%', padding: '8px 10px', border: 'none', outline: 'none', fontSize: 13 }}
              />
            </div>
          </div>

          {registering && (
            <label style={{ display: 'block', marginBottom: 14 }}>
              {isAr ? 'تأكيد كلمة المرور' : 'Confirmation du mot de passe'}
              <input type="password" required autoComplete="new-password" value={confirmation}
                onChange={(e) => setConfirmation(e.target.value)}
                style={{ display: 'block', width: '100%', border: '1px solid #cbd5e1', padding: 8, borderRadius: 6 }} />
            </label>
          )}
          <button
            type="submit"
            disabled={loading}
            style={{
              width: '100%',
              backgroundColor: 'var(--primary-navy)',
              color: '#ffffff',
              padding: 10,
              borderRadius: 6,
              fontSize: 14,
              fontWeight: 700,
              cursor: loading ? 'not-allowed' : 'pointer',
            }}
          >
            {loading ? (isAr ? 'جاري التحقق...' : 'Chargement…')
              : registering ? (isAr ? 'إنشاء حساب' : 'Créer un compte')
              : (isAr ? 'دخول' : 'Se connecter')}
          </button>
        </form>
      </div>
    </div>
  );
};
