import '@/app/global.css';
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import ErrorBoundary from '@/components/ErrorBoundary';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'Personal Sonnet System',
  description: 'AI coding assistant with smart routing, interactive analytics, and multi-provider support',
  keywords: 'AI, assistant, analytics, dashboard, multi-provider, TypeScript, Next.js, FastAPI',
  authors: [{ name: 'Personal Sonnet System' }],
  viewport: 'width=device-width, initial-scale=1',
  icons: {
    icon: '/favicon.ico',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <ErrorBoundary>
          <div className="min-h-screen bg-gray-50">
            {children}
          </div>
        </ErrorBoundary>
      </body>
    </html>
  );
}