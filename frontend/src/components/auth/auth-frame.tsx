import Image from "next/image";
import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { ThemeToggle } from "@/components/theme-toggle";

/** Split-screen frame for sign-in and sign-up: form on the left, product showcase on the right. */
export async function AuthFrame({ children, footer }: { children: React.ReactNode; footer: React.ReactNode }) {
  const t = await getTranslations("auth");
  return (
    <main className="liquid-auth grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="flex flex-col px-5 py-5 sm:px-10 sm:py-8">
        <header className="flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-2.5 font-display text-lg font-bold tracking-tight">
            <Image src="/logo.png" alt="" width={28} height={28} className="size-7" priority />
            Vidrio
          </Link>
          <ThemeToggle className="rounded-full border border-border bg-background/80 p-2.5" tooltipSide="bottom" />
        </header>
        <div className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-10 sm:py-14">
          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-xl shadow-black/5 sm:p-10">
            {children}
            <p className="mt-7 border-t border-border pt-5 text-center text-sm text-muted-foreground">{footer}</p>
          </div>
        </div>
      </div>
      <aside className="relative m-5 ml-0 hidden min-h-[40rem] overflow-hidden rounded-[2.5rem] bg-stone-950 lg:block lg:m-6 lg:ml-0">
        <Image
          src="/clips/source.jpg"
          alt=""
          fill
          sizes="(min-width: 1024px) 50vw, 1px"
          className="object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black via-black/45 to-black/10" />
        <div className="absolute inset-x-0 bottom-0 p-10 text-white xl:p-14">
          <p className="max-w-lg font-display text-4xl font-bold leading-tight tracking-tight xl:text-5xl">
            {t("frame.headline")}<br /><span className="text-white/75">{t("frame.headlineMuted")}</span>
          </p>
          <p className="mt-5 max-w-sm text-sm leading-relaxed text-white/80">{t("frame.caption")}</p>
        </div>
      </aside>
    </main>
  );
}
