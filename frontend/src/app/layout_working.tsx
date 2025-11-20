import React from 'react';
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({ 
  subsets: ['latin'],
  variable: '--font-inter',
})

export const metadata: Metadata = {
  title: 'User Stories Search System',
  description: 'AI-powered search and analysis for user stories with semantic, keyword, and hybrid search capabilities.',
  keywords: ['user stories', 'search', 'AI', 'LangChain', 'semantic search', 'vector search'],
  authors: [{ name: 'User Stories Team' }],
}

export const viewport = {
  width: 'device-width',
  initialScale: 1,
}

// Simple providers wrapper for now
function SimpleProviders({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body className={`${inter.className} antialiased`}>
        <SimpleProviders>
          <div id="root" className="min-h-screen">
            {children}
          </div>
        </SimpleProviders>
      </body>
    </html>
  )
}
