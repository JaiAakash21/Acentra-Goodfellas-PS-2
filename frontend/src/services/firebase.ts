<<<<<<< HEAD
import { initializeApp, getApps, getApp, type FirebaseApp } from 'firebase/app';
import { getAuth, type Auth } from 'firebase/auth';
import { getFirestore, type Firestore } from 'firebase/firestore';
=======
import { initializeApp, getApps, getApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

const apiKey = process.env.NEXT_PUBLIC_FIREBASE_API_KEY;
const authDomain = process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN;
const projectId = process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID;
const storageBucket = process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET;
const messagingSenderId = process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID;
const appId = process.env.NEXT_PUBLIC_FIREBASE_APP_ID;

<<<<<<< HEAD
export const isFirebaseConfigured = Boolean(apiKey && projectId);
=======
if (!apiKey || !projectId) {
  throw new Error(
    '[Firebase Web Client] Missing required Firebase configuration in environment. ' +
    'Please set NEXT_PUBLIC_FIREBASE_API_KEY and NEXT_PUBLIC_FIREBASE_PROJECT_ID in .env.local.'
  );
}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

const firebaseConfig = {
  apiKey,
  authDomain,
  projectId,
  storageBucket,
  messagingSenderId,
  appId,
};

<<<<<<< HEAD
/**
 * Firebase is OPTIONAL: without NEXT_PUBLIC_FIREBASE_* config the app runs in
 * local dev mode (see apiClient.ts, which gates on the same env vars).
 * Never throw at module load — this file is imported during `next build`
 * prerendering, where a hard throw fails the whole build.
 */
function createFirebaseApp(): FirebaseApp | null {
  if (!isFirebaseConfigured) {
    return null;
  }
  try {
    return getApps().length > 0 ? getApp() : initializeApp(firebaseConfig);
  } catch (err) {
    console.error('[Firebase Web Client] Failed to initialize Firebase:', err);
    return null;
  }
}

const app = createFirebaseApp();

export const auth: Auth | null = app ? getAuth(app) : null;
export const db: Firestore | null = app ? getFirestore(app) : null;
=======
// Initialize Firebase client safely exactly once
const app = getApps().length > 0 ? getApp() : initializeApp(firebaseConfig);

export const auth = getAuth(app);
export const db = getFirestore(app);
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
export default app;
