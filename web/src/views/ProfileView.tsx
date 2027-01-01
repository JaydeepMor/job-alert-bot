import { useState } from "react";
import { ProfileForm } from "../components/ProfileForm";
import { deleteAccount, type Profile } from "../lib/api";

interface Props {
  profile: Profile;
  onSaved: (profile: Profile) => void;
  onSignOut: () => void;
  onError: (message: string) => void;
}

export function ProfileView({ profile, onSaved, onSignOut, onError }: Props) {
  const [confirm, setConfirm] = useState("");
  const [deleting, setDeleting] = useState(false);

  const remove = async () => {
    setDeleting(true);
    try {
      await deleteAccount();
      window.location.hash = "";
      window.location.reload();
    } catch (e) {
      onError((e as Error).message);
      setDeleting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <section className="surface rounded-xl p-5 sm:p-6" aria-labelledby="profile-heading">
        <h2 id="profile-heading" className="text-2xl font-bold">
          Your profile
        </h2>
        <div className="mt-5">
          <ProfileForm profile={profile} submitLabel="Save changes" onSaved={onSaved} />
        </div>
      </section>

      <section className="surface rounded-xl p-5 sm:p-6" aria-labelledby="account-heading">
        <h2 id="account-heading" className="text-lg font-bold">
          Account
        </h2>
        <button type="button" className="btn-quiet mt-3" onClick={onSignOut}>
          Sign out
        </button>

        <div className="mt-6 border-t border-line pt-5 dark:border-night-line">
          <h3 className="font-bold text-danger">Delete account</h3>
          <p className="muted mt-1 text-sm">
            This permanently deletes your profile and your saved and applied jobs. It can't be undone. Type <strong>DELETE</strong> to confirm.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <input className="field max-w-48" value={confirm} onChange={(e) => setConfirm(e.target.value)} aria-label="Type DELETE to confirm" />
            <button type="button" className="btn border border-danger text-danger hover:bg-danger hover:text-white" disabled={confirm !== "DELETE" || deleting} onClick={remove}>
              {deleting ? "Deleting…" : "Delete my account"}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
