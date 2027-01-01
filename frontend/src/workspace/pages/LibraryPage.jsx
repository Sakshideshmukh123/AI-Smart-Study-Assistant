import { Card, PageHeader } from "../../components/ui";
import { DocumentList, UploadPanel } from "../shared";

export default function LibraryPage() {
  return (
    <>
      <PageHeader title="Knowledge Library" description="Course files used for question papers and analysis." />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <Card><h2 className="mb-3 text-lg">Documents</h2><DocumentList /></Card>
        <Card><h2 className="mb-4 text-lg">Add documents</h2><UploadPanel /></Card>
      </div>
    </>
  );
}
