import { AssistantConsole } from "@/components/assistant/assistant-console";
import { PageBody, PageHeader } from "@/components/shared/page";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "AI Spacecraft Assistant · ORBIT" };

export default function AssistantPage() {
    return (
        <PageBody>
            <PageHeader
                eyebrow="ORBIT AI Assistant · Synthetic Decision Support"
                title="Investigate with traceable evidence"
                description="Ask about spacecraft status, telemetry, incidents, and the synthetic fleet. Every answer is retrieved from ORBIT data first, separates observations from hypotheses, and cites run or configuration references."
            />
            <AssistantConsole />
        </PageBody>
    );
}
