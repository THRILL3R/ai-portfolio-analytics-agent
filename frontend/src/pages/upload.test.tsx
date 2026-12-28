import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';

const HEALTH = { status: 'ok', database_ready: true, dataset_rows: 16515, llm_enabled: false, gemini_configured: false };
let calls: { url: string; method: string; uploadId: string | undefined; body?: string }[] = [];
let enabled = true;
let reply: (url: string, method: string) => Response | unknown;

beforeEach(() => {
  calls = [];
  enabled = true;
  sessionStorage.clear();
  reply = (url, method) => {
    if (url === '/api/health') return HEALTH;
    if (url === '/api/upload') return method === 'POST' ? { upload_id: 'abc', holdings: 2 } : { enabled };
    if (url === '/api/portfolios') return [];
    return {};
  };
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET';
    calls.push({ url, method, uploadId: (init?.headers as Record<string, string>)?.['X-Upload-Id'], body: init?.body as string });
    const body = reply(url, method);
    return body instanceof Response ? body : new Response(JSON.stringify(body), { status: 200 });
  }));
});
afterEach(() => sessionStorage.clear());

const renderPortfolios = () => render(<MemoryRouter initialEntries={['/portfolios']}><App /></MemoryRouter>);
const csv = new File(['symbol,asset_type,sector,quantity,price\nAAA,Stock,Energy,1,1\n'], 'mine.csv', { type: 'text/csv' });

describe('uploading a holdings file', () => {
  it('sends the file, then asks for data with the upload id', async () => {
    renderPortfolios();
    await userEvent.setup().upload(await screen.findByLabelText('Holdings CSV file'), csv);
    expect(await screen.findByText(/using your uploaded portfolio/i)).toBeInTheDocument();
    const post = calls.find((c) => c.url === '/api/upload' && c.method === 'POST')!;
    expect(JSON.parse(post.body!).csv).toContain('AAA,Stock,Energy');
    await waitFor(() => expect(calls.some((c) => c.url === '/api/portfolios' && c.uploadId === 'abc')).toBe(true));
  });

  it('shows why a file was rejected', async () => {
    const base = reply;
    reply = (url, method) => url === '/api/upload' && method === 'POST'
      ? new Response(JSON.stringify({ detail: 'Line 2: price must be a number greater than zero.' }), { status: 422 })
      : base(url, method);
    renderPortfolios();
    await userEvent.setup().upload(await screen.findByLabelText('Holdings CSV file'), csv);
    expect(await screen.findByText(/Line 2: price/)).toBeInTheDocument();
    expect(screen.queryByText(/using your uploaded portfolio/i)).not.toBeInTheDocument();
  });

  it('goes back to the sample data on request', async () => {
    sessionStorage.setItem('uploadId', 'abc');
    renderPortfolios();
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Use sample data' }));
    await waitFor(() => expect(screen.queryByText(/using your uploaded portfolio/i)).not.toBeInTheDocument());
    expect(calls.some((c) => c.url === '/api/upload' && c.method === 'DELETE' && c.uploadId === 'abc')).toBe(true);
    expect(sessionStorage.getItem('uploadId')).toBeNull();
  });

  it('stops calling the data a sample while an upload is in use', async () => {
    sessionStorage.setItem('uploadId', 'abc');
    renderPortfolios();
    expect(await screen.findByText('Your portfolio explorer')).toBeInTheDocument();
    expect(screen.getByText('Your uploaded data')).toBeInTheDocument();
    expect(screen.queryByText(/sample dataset/i)).not.toBeInTheDocument();
  });

  it('offers no upload when the server has it switched off', async () => {
    enabled = false;
    renderPortfolios();
    await waitFor(() => expect(calls.some((c) => c.url === '/api/upload')).toBe(true));
    expect(screen.queryByLabelText('Holdings CSV file')).not.toBeInTheDocument();
  });
});

describe('follow-up questions', () => {
  it('sends the previous question and shows how the follow-up was read', async () => {
    const base = reply;
    let asked = 0;
    reply = (url, method) => {
      if (url !== '/api/ask') return base(url, method);
      asked += 1;
      return {
        status: 'success', question: asked === 1 ? 'first question' : 'expanded question', selected_tool: null, route_reason: 'r', error: null, result: null,
        ...(asked === 2 ? { interpreted_question: 'expanded question' } : {}),
      };
    };
    const user = userEvent.setup();
    render(<MemoryRouter initialEntries={['/ask']}><App /></MemoryRouter>);
    for (const q of ['first question', 'and for Y?']) {
      await user.type(screen.getByLabelText('Your question'), q);
      await user.click(screen.getByRole('button', { name: 'Ask' }));
      await waitFor(() => expect(calls.filter((c) => c.url === '/api/ask')).toHaveLength(q === 'first question' ? 1 : 2));
    }
    const bodies = calls.filter((c) => c.url === '/api/ask').map((c) => JSON.parse(c.body!));
    expect(bodies[0]).toEqual({ question: 'first question' });
    expect(bodies[1]).toEqual({ question: 'and for Y?', previous_question: 'first question' });
    expect(await screen.findByText('Read as:')).toBeInTheDocument();
  });
});
