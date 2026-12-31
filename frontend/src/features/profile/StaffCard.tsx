import type { Profile } from "../../api/types";

const initials = (name: string) =>
  name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2);

/** The plastic card people wear at work, with a slot for the clip. */
export function StaffCard({ profile }: { profile: Profile }) {
  return (
    <div className="w-full max-w-[320px] overflow-hidden rounded-2xl bg-card shadow-object">
      <div className="bg-accent px-6 pt-4 pb-16">
        <div className="mx-auto h-3 w-14 rounded-full bg-page shadow-slot" />
        <p className="mt-6 text-sm text-white">Staff card</p>
      </div>
      <div className="px-6 pb-8">
        <div
          aria-hidden="true"
          className="-mt-12 grid size-24 place-items-center rounded-xl bg-raised text-3xl font-medium text-accent shadow-photo"
        >
          {initials(profile.name)}
        </div>
        <p className="mt-6 text-xl font-medium">{profile.name}</p>
        <p className="mt-1 text-ink-secondary">{profile.job_title}</p>
        <p className="mt-6 border-t border-line pt-4 text-sm text-ink-secondary">
          {profile.department}
        </p>
      </div>
    </div>
  );
}
