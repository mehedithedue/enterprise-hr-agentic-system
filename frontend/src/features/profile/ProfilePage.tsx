import { useState } from "react";

import { useMyProfile } from "../../api/queries";
import type { Me, Profile } from "../../api/types";
import { Button } from "../../components/Button";
import { Detail } from "../../components/Detail";
import { LoadError, Loading } from "../../components/Messages";
import { ContactForm } from "./ContactForm";
import { StaffCard } from "./StaffCard";

function Details({ me, profile }: { me: Me; profile: Profile }) {
  const [view, setView] = useState<"details" | "form" | "cancelled" | "saved">("details");

  return (
    <div className="max-w-xl flex-1">
      <dl className="border-t border-line">
        <Detail label="Reports to" value={profile.manager_name ?? "Nobody"} />
        <Detail label="Work email" value={me.email} />
        {view !== "form" && (
          <>
            <Detail label="Phone" value={profile.phone} />
            <Detail label="Address" value={profile.address} />
          </>
        )}
      </dl>
      {view === "form" ? (
        <ContactForm
          profile={profile}
          onCancel={() => setView("cancelled")}
          onSaved={() => setView("saved")}
        />
      ) : (
        me.permissions.includes("profile.update_contact") && (
          <Button
            look="secondary"
            className="mt-6"
            // Back from the form, the keyboard should be where it was before.
            autoFocus={view !== "details"}
            onClick={() => setView("form")}
          >
            Edit contact details
          </Button>
        )
      )}
      <p role="status" className="mt-4 text-sm text-ink-secondary empty:hidden">
        {view === "saved" && "Contact details saved."}
      </p>
      <p className="mt-4 text-sm text-ink-muted">
        Only you and HR can see your phone number and address.
      </p>
    </div>
  );
}

export function ProfilePage({ me }: { me: Me }) {
  const { data: profile, error, refetch } = useMyProfile();

  return (
    <>
      <title>Your profile | HR Assistant</title>
      <h1 className="mb-8 text-3xl font-medium">Your profile</h1>
      {profile ? (
        <div className="flex flex-col gap-8 xl:flex-row xl:gap-16">
          <StaffCard profile={profile} />
          <Details me={me} profile={profile} />
        </div>
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="your profile" />
      )}
    </>
  );
}
