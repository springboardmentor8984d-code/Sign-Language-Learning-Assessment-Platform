// app/learn/asl/page.tsx
// Renders the real 26 alphabet classes from data/signs.json (generated
// from the actual dataset in Phase 3). No hardcoded letters/images.

import Link from "next/link";
import Image from "next/image";
import signsData from "@/data/signs.json";
import type { SignsMetadata } from "@/lib/types";

const signs = signsData as SignsMetadata;

export default function ASLAlphabetPage() {
  // Only the 26 real letters for this view. "del" / "nothing" / "space"
  // are real dataset classes too (used by the model), just not shown
  // as alphabet tiles here.
  const letters = Object.values(signs)
    .filter((s) => s.type === "alphabet")
    .sort((a, b) => a.name.localeCompare(b.name));

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-3xl font-semibold mb-1">Learn: ASL Alphabet</h1>
        <p className="text-neutral-400 mb-8">
          {letters.length} letters &middot; reference images pulled directly
          from the real ASL Alphabet dataset
        </p>

        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-4">
          {letters.map((sign) => (
            <Link
              key={sign.name}
              href={`/learn/asl/${sign.name}`}
              className="group rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden hover:border-neutral-500 transition-colors"
            >
              <div className="relative aspect-square bg-neutral-800">
                <Image
                  src={sign.reference_image}
                  alt={`ASL sign for ${sign.name}`}
                  fill
                  className="object-cover"
                  sizes="(max-width: 768px) 25vw, 16vw"
                />
              </div>
              <div className="p-3 text-center">
                <span className="text-xl font-bold group-hover:text-white">
                  {sign.name}
                </span>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </main>
  );
}
