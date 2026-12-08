import { Language, UserRole } from '../types';

/**
 * Canonical role helpers shared by the UI.
 * "avocat" is the business label; "juriste" is kept as a compatible alias.
 * API-side authorization remains the source of truth.
 */

export const isLawyerRole = (role?: string | null): boolean =>
  role === 'juriste' || role === 'avocat';

export const isAdminRole = (role?: string | null): boolean => role === 'admin';

export const canManageDossiers = (role?: string | null): boolean =>
  isLawyerRole(role) || isAdminRole(role);

export const getRoleLabel = (role: string | null | undefined, language: Language): string => {
  const isAr = language === 'ar';
  if (isAdminRole(role)) return isAr ? 'مسؤول' : 'Admin';
  if (isLawyerRole(role)) return isAr ? 'محامٍ' : 'Avocat';
  if (role === 'citoyen' || role === 'user') return isAr ? 'مستخدم' : 'Utilisateur';
  return isAr ? 'زائر' : 'Invité';
};

export const getRoleDescription = (
  role: string | null | undefined,
  language: Language,
): string => {
  const isAr = language === 'ar';
  if (isAdminRole(role)) {
    return isAr
      ? 'إشراف كامل: جميع الملفات والمحاضر، تحديث الحالات وإدارة الأدوار.'
      : 'Supervision complète : tous les dossiers et accords, mise à jour des statuts et gestion des rôles.';
  }
  if (isLawyerRole(role)) {
    return isAr
      ? 'الملفات المسندة إليك والملفات غير المسندة، تحديث الحالات الرسمية مع سجل تتبع تلقائي.'
      : 'Dossiers qui vous sont assignés et file d’attente non assignée, mise à jour des statuts avec trace automatique.';
  }
  if (role === 'citoyen' || role === 'user') {
    return isAr
      ? 'إيداع الطلبات، إنشاء محاضر الصلح وتتبع ملفاتك الخاصة فقط.'
      : 'Dépôt E-Filing, création d’accords de médiation et suivi de vos propres dossiers.';
  }
  return isAr
    ? 'سجّل الدخول لتفعيل صلاحيات دورك.'
    : 'Connectez-vous pour activer les permissions liées à votre rôle.';
};
