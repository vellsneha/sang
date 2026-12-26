"use client";

import { useRouter } from "next/navigation";
import { CampaignForm } from "@/components/campaign-form";

export default function Studio() {
  const router = useRouter();
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Marketing Studio</h1>
      <CampaignForm done={c => router.push(`/campaigns/${c.id}`)} />
    </div>
  );
}
