import React from 'react';
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Providers } from '../components/Providers';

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

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body className={`${inter.className} antialiased`}>
        <Providers>
          <div id="root" className="min-h-screen">
            {children}
          </div>
        </Providers>
      </body>
    </html>
  )
}
