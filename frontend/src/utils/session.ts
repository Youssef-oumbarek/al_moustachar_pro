/**
 * Account-scoped browser storage helpers.
 *
 * Dossier references are personal data: they must never survive a logout or a
 * role/account switch. We therefore namespace them by user id and provide a
 * single purge helper used by the auth transitions in ``App``.
 */

export type AccountRefKind = 'efiling' | 'mediation';

const LEGACY_KEYS: Record<AccountRefKind, string> = {
  efiling: 'almoustachar_efiling_ref',
  mediation: 'almoustachar_mediation_ref',
};

const NAMESPACE = 'almoustachar_account_ref';

const accountRefKey = (kind: AccountRefKind, userId: string) =>
  `${NAMESPACE}:${kind}:${userId}`;

export const storeAccountRef = (
  kind: AccountRefKind,
  userId: string | null | undefined,
  reference: string,
): void => {
  if (!userId || !reference) return;
  localStorage.setItem(accountRefKey(kind, userId), reference);
  // Drop any legacy unscoped value so it cannot leak to another account.
  localStorage.removeItem(LEGACY_KEYS[kind]);
};

export const consumeAccountRef = (
  kind: AccountRefKind,
  userId: string | null | undefined,
): string | null => {
  if (!userId) return null;
  const key = accountRefKey(kind, userId);
  const value = localStorage.getItem(key);
  if (value) localStorage.removeItem(key);
  // Legacy values are only consumed after the user is known, never before.
  localStorage.removeItem(LEGACY_KEYS[kind]);
  return value;
};

export const clearAccountScopedStorage = (): void => {
  const toRemove: string[] = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const key = localStorage.key(i);
    if (!key) continue;
    if (
      key === LEGACY_KEYS.efiling ||
      key === LEGACY_KEYS.mediation ||
      key.startsWith(`${NAMESPACE}:`)
    ) {
      toRemove.push(key);
    }
  }
  toRemove.forEach((key) => localStorage.removeItem(key));
};

/**
 * Drop references belonging to any other account while keeping the ones of the
 * account currently restoring its session. Legacy unscoped keys are removed
 * because their owner can no longer be proven.
 */
export const pruneAccountScopedStorage = (userId: string): void => {
  const toRemove: string[] = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const key = localStorage.key(i);
    if (!key) continue;
    if (key === LEGACY_KEYS.efiling || key === LEGACY_KEYS.mediation) {
      toRemove.push(key);
    } else if (key.startsWith(`${NAMESPACE}:`) && !key.endsWith(`:${userId}`)) {
      toRemove.push(key);
    }
  }
  toRemove.forEach((key) => localStorage.removeItem(key));
};
