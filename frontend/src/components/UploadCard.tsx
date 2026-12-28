import { useEffect, useState } from 'react';
import { ApiError, api } from '../api/client';
import { setUploadId } from '../api/upload';
import { ErrorNotice } from './ui';

/** Shown only when the server allows uploads. */
export function UploadCard() {
  const [enabled, setEnabled] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    api.uploadState().then((s) => active && setEnabled(s.enabled === true)).catch(() => {});
    return () => { active = false; };
  }, []);

  if (!enabled) return null;

  const send = async (file: File) => {
    setBusy(true);
    setError(null);
    try {
      const { upload_id } = await api.upload(await file.text());
      setUploadId(upload_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The file could not be uploaded.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card mb-6 p-5" aria-label="Use your own holdings">
      <h2 className="text-headline-sm text-indigo-900">Use your own holdings</h2>
      <p className="mt-1 text-body-sm text-text-secondary">
        CSV columns: <code className="font-mono">symbol, asset_type, sector, quantity, price</code>; optional{' '}
        <code className="font-mono">company_name, cost_basis</code>. Asset type is Stock or Bond. Kept temporarily, never added
        to the sample data. With Gemini on, names from your file can be sent to Google when you ask a question.
      </p>
      <input
        type="file"
        accept=".csv,text/csv"
        aria-label="Holdings CSV file"
        disabled={busy}
        className="mt-3 block text-body-sm"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = '';
          if (file) void send(file);
        }}
      />
      {error && <div className="mt-3"><ErrorNotice message={error} /></div>}
    </section>
  );
}
