import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { ThemeProvider } from "next-themes";
import { afterEach, describe, expect, it, vi } from "vitest";

import english from "../../../messages/en/marketing.json";
import shell from "../../../messages/en/shell.json";
import { TooltipProvider } from "@/components/ui/tooltip";
import { COMPANY_NAME } from "@/lib/site";
import { SiteFooter } from "./site-footer";

describe("SiteFooter", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("displays the operating company name", () => {
    vi.stubGlobal("matchMedia", () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} }));
    render(
      <ThemeProvider attribute="class" defaultTheme="light" enableSystem={false}>
        <NextIntlClientProvider locale="en" messages={{ marketing: english, shell }}>
          <TooltipProvider>
            <SiteFooter />
          </TooltipProvider>
        </NextIntlClientProvider>
      </ThemeProvider>,
    );

    expect(screen.getByText(`Vidrio is operated by ${COMPANY_NAME}.`)).toBeVisible();
  });
});
