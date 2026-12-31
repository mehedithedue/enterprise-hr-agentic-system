import { useMyProfile } from "../../api/queries";
import type { Me } from "../../api/types";
import { LoadError, Loading } from "../../components/Messages";
import { StaffCard } from "./StaffCard";

function Detail({ label, value }: { label: string; value: string | null }) {
  return (
    <div className="grid gap-1 border-b border-line py-4 sm:grid-cols-[160px_1fr] sm:gap-4">
      <dt className="text-sm text-ink-muted sm:leading-6">{label}</dt>
      <dd className="break-words tabular-nums">{value ?? "Not set"}</dd>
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
          <div className="max-w-xl flex-1">
            <dl className="border-t border-line">
              <Detail label="Reports to" value={profile.manager_name ?? "Nobody"} />
              <Detail label="Work email" value={me.email} />
              <Detail label="Phone" value={profile.phone} />
              <Detail label="Address" value={profile.address} />
            </dl>
            <p className="mt-4 text-sm text-ink-muted">
              Only you and HR can see your phone number and address.
            </p>
          </div>
        </div>
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="your profile" />
      )}
    </>
  );
}
