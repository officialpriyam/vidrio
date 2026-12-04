"use client";

import { ThemeProvider as NextThemesProvider } from "next-themes";

/** Light by default; the saved choice follows the visitor across every page. */
export function ThemeProvider({ children }: { children: React.ReactNode }) {
  return (
    <NextThemesProvider
      attribute="class"
      defaultTheme="light"
      enableSystem={false}
      disableTransitionOnChange
    >
      {children}
    </NextThemesProvider>
  );
}
