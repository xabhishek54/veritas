import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DisclaimerBanner } from "../components/common/DisclaimerBanner";
import { DatasetStatusBanner } from "../components/common/DatasetStatusBanner";

describe("DisclaimerBanner", () => {
  it("renders mandatory educational and paper-portfolio disclosures", () => {
    render(<DisclaimerBanner />);
    expect(
      screen.getByText(/Educational research — not personalised investment advice/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Paper portfolio only — no trades are executed/i)
    ).toBeInTheDocument();
  });
});

describe("DatasetStatusBanner", () => {
  it("labels synthetic fixture data explicitly", () => {
    render(
      <DatasetStatusBanner
        isLoading={false}
        isError={false}
        status={{
          has_dataset: true,
          dataset_version: "synthetic-demo-v1",
          cutoff_at: "2026-06-30T15:30:00Z",
          is_synthetic: true,
          company_count: 2,
          price_observation_count: 90,
          quarantined_count: 0,
          llm_provider: "mock",
          warnings: ["Synthetic vertical-slice fixture dataset is active."],
        }}
      />
    );

    expect(screen.getByText("SYNTHETIC FIXTURE")).toBeInTheDocument();
    expect(screen.getByText("synthetic-demo-v1")).toBeInTheDocument();
  });
});
