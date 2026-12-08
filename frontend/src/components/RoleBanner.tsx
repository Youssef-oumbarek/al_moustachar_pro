import React from 'react';
import { Eye, LogIn, Shield, ShieldCheck, User as UserIcon } from 'lucide-react';
import { Language, User as UserType } from '../types';
import { getRoleDescription, getRoleLabel, isAdminRole, isLawyerRole } from '../utils/roles';

interface RoleBannerProps {
  user: UserType | null;
  language: Language;
  context?: 'tracking' | 'efiling' | 'mediation';
  onOpenAuth?: () => void;
}

export const RoleBanner: React.FC<RoleBannerProps> = ({
  user,
  language,
  context = 'tracking',
  onOpenAuth,
}) => {
  const isAr = language === 'ar';
  const role = user?.role;

  const theme = isAdminRole(role)
    ? { bg: '#f5f3ff', border: '#ddd6fe', accent: '#6d28d9', text: '#4c1d95' }
    : isLawyerRole(role)
      ? { bg: '#fffbeb', border: '#fde68a', accent: '#b45309', text: '#78350f' }
      : role === 'citoyen' || role === 'user'
        ? { bg: '#eff6ff', border: '#bfdbfe', accent: '#1d4ed8', text: '#1e3a8a' }
        : { bg: '#f8fafc', border: '#e2e8f0', accent: '#64748b', text: '#334155' };

  const Icon = isAdminRole(role)
    ? ShieldCheck
    : isLawyerRole(role)
      ? Shield
      : role
        ? UserIcon
        : Eye;

  const contextLabel =
    context === 'efiling'
      ? isAr
        ? 'إيداع الطلبات'
        : 'Dépôt E-Filing'
      : context === 'mediation'
        ? isAr
          ? 'الوساطة والصلح'
          : 'Médiation'
        : isAr
          ? 'تتبع الملفات'
          : 'Suivi de dossier';

  if (!user) {
    return (
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12,
          flexWrap: 'wrap',
          padding: '12px 16px',
          marginBottom: 20,
          borderRadius: 10,
          border: '1px solid #bfdbfe',
          borderInlineStart: '4px solid #1d4ed8',
          backgroundColor: '#eff6ff',
          color: '#1e3a8a',
          textAlign: 'start',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, minWidth: 0 }}>
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: 30,
              height: 30,
              borderRadius: 8,
              backgroundColor: '#ffffff',
              color: '#1d4ed8',
              flexShrink: 0,
            }}
            aria-hidden="true"
          >
            <Eye size={17} />
          </span>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 13, fontWeight: 800 }}>
              {isAr ? 'الولوج إلى الفضاء الشخصي' : 'Accès à votre espace personnel'}
              <span style={{ fontWeight: 500, opacity: 0.8 }}> • {contextLabel}</span>
            </div>
            <div style={{ fontSize: 11.5, lineHeight: 1.45, marginTop: 2, opacity: 0.9 }}>
              {isAr
                ? 'يرجى تسجيل الدخول لعرض ملفاتك ومحاضر الصلح الخاصة بك فقط.'
                : 'Connectez-vous pour afficher uniquement vos dossiers et accords personnels.'}
            </div>
          </div>
        </div>

        {onOpenAuth && (
          <button
            type="button"
            onClick={onOpenAuth}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              border: '1px solid #1d4ed8',
              backgroundColor: '#ffffff',
              color: '#1d4ed8',
              borderRadius: 6,
              padding: '6px 12px',
              fontSize: 12,
              fontWeight: 700,
              cursor: 'pointer',
            }}
          >
            <LogIn size={14} />
            <span>{isAr ? 'تسجيل الدخول' : 'Se connecter'}</span>
          </button>
        )}
      </div>
    );
  }

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 12,
        flexWrap: 'wrap',
        padding: '12px 16px',
        marginBottom: 20,
        borderRadius: 10,
        border: `1px solid ${theme.border}`,
        borderInlineStart: `4px solid ${theme.accent}`,
        backgroundColor: theme.bg,
        color: theme.text,
        textAlign: 'start',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, minWidth: 0 }}>
        <span
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: 30,
            height: 30,
            borderRadius: 8,
            backgroundColor: '#ffffff',
            color: theme.accent,
            flexShrink: 0,
          }}
          aria-hidden="true"
        >
          <Icon size={17} />
        </span>
        <div style={{ minWidth: 0 }}>
          <div style={{ fontSize: 13, fontWeight: 800 }}>
            {getRoleLabel(role, language)}
            <span style={{ fontWeight: 500, opacity: 0.8 }}> • {contextLabel}</span>
          </div>
          <div style={{ fontSize: 11.5, lineHeight: 1.45, marginTop: 2, opacity: 0.9 }}>
            {getRoleDescription(role, language)}
          </div>
        </div>
      </div>

      {user && (
        <span
          style={{
            fontSize: 11,
            fontWeight: 600,
            color: theme.text,
            backgroundColor: '#ffffff',
            border: `1px solid ${theme.border}`,
            borderRadius: 999,
            padding: '3px 9px',
            maxWidth: 220,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
          title={user.email}
        >
          {user.email}
        </span>
      )}
    </div>
  );
};
