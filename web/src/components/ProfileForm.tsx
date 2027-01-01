import { getCountries, getCountryCallingCode, type CountryCode } from "libphonenumber-js";
import { parsePhoneNumberWithError } from "libphonenumber-js";
import { useId, useMemo, useState } from "react";
import { saveProfile, type Profile } from "../lib/api";
import { countryName } from "../lib/labels";
import { validateProfile, type ProfileErrors } from "../lib/validation";

interface Props {
  profile: Profile;
  submitLabel: string;
  onSaved: (profile: Profile) => void;
}

function guessCountry(): string {
  const region = navigator.language.split("-")[1]?.toUpperCase();
  return region && (getCountries() as string[]).includes(region) ? region : "";
}

function nationalNumber(profile: Profile): string {
  if (!profile.phone_e164) return "";
  try {
    return parsePhoneNumberWithError(profile.phone_e164).formatNational();
  } catch {
    return profile.phone_e164;
  }
}

export function ProfileForm({ profile, submitLabel, onSaved }: Props) {
  const id = useId();
  const [fullName, setFullName] = useState(profile.full_name ?? "");
  const [profileTitle, setProfileTitle] = useState(profile.profile_title ?? "");
  const [phoneCountry, setPhoneCountry] = useState(profile.phone_country ?? guessCountry());
  const [phoneNumber, setPhoneNumber] = useState(nationalNumber(profile));
  const [errors, setErrors] = useState<ProfileErrors>({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const countries = useMemo(
    () =>
      (getCountries() as CountryCode[])
        .map((code) => ({ code, name: countryName(code), dial: getCountryCallingCode(code) }))
        .sort((a, b) => a.name.localeCompare(b.name)),
    [],
  );

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    const result = validateProfile({ fullName, profileTitle, phoneCountry, phoneNumber });
    setErrors(result.errors);
    if (!result.value) return;
    setSaving(true);
    try {
      const saved = await saveProfile(profile.id, result.value);
      setMessage("Profile saved.");
      onSaved(saved);
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const describe = (field: keyof ProfileErrors) => (errors[field] ? `${id}-${field}-error` : undefined);

  return (
    <form onSubmit={submit} noValidate className="space-y-5">
      <div>
        <label htmlFor={`${id}-name`} className="block text-sm font-bold">
          Name <span aria-hidden="true">*</span>
        </label>
        <input
          id={`${id}-name`}
          className="field mt-1"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          autoComplete="name"
          required
          maxLength={80}
          aria-invalid={Boolean(errors.fullName)}
          aria-describedby={describe("fullName")}
        />
        {errors.fullName && (
          <p id={`${id}-fullName-error`} className="mt-1 text-sm text-danger">
            {errors.fullName}
          </p>
        )}
      </div>

      <div>
        <label htmlFor={`${id}-email`} className="block text-sm font-bold">
          Email
        </label>
        <input id={`${id}-email`} className="field mt-1 opacity-75" value={profile.email ?? ""} readOnly aria-describedby={`${id}-email-hint`} />
        <p id={`${id}-email-hint`} className="muted mt-1 text-xs">
          From your Google or GitHub account. It's never shown to anyone and we never email you.
        </p>
      </div>

      <div>
        <label htmlFor={`${id}-title`} className="block text-sm font-bold">
          Profile title <span className="muted font-normal">(optional)</span>
        </label>
        <input
          id={`${id}-title`}
          className="field mt-1"
          value={profileTitle}
          onChange={(e) => setProfileTitle(e.target.value)}
          placeholder="e.g. Senior DevOps Engineer"
          maxLength={100}
          aria-invalid={Boolean(errors.profileTitle)}
          aria-describedby={errors.profileTitle ? describe("profileTitle") : `${id}-title-hint`}
        />
        {errors.profileTitle ? (
          <p id={`${id}-profileTitle-error`} className="mt-1 text-sm text-danger">
            {errors.profileTitle}
          </p>
        ) : (
          <p id={`${id}-title-hint`} className="muted mt-1 text-xs">
            Used to pre-fill your job search. You can always clear it.
          </p>
        )}
      </div>

      <div>
        <span className="block text-sm font-bold" id={`${id}-phone-label`}>
          Mobile number <span className="muted font-normal">(optional)</span>
        </span>
        <div className="mt-1 grid grid-cols-[minmax(0,11rem)_1fr] gap-2">
          <select
            className="field"
            value={phoneCountry}
            onChange={(e) => setPhoneCountry(e.target.value)}
            aria-label="Country code"
            aria-describedby={`${id}-phone-label`}
          >
            <option value="">Country code</option>
            {countries.map((c) => (
              <option key={c.code} value={c.code}>
                {c.name} (+{c.dial})
              </option>
            ))}
          </select>
          <input
            className="field"
            type="tel"
            inputMode="tel"
            autoComplete="tel-national"
            value={phoneNumber}
            onChange={(e) => setPhoneNumber(e.target.value.slice(0, 25))}
            aria-label="Mobile number"
            aria-invalid={Boolean(errors.phoneNumber)}
            aria-describedby={describe("phoneNumber")}
          />
        </div>
        {errors.phoneNumber ? (
          <p id={`${id}-phoneNumber-error`} className="mt-1 text-sm text-danger">
            {errors.phoneNumber}
          </p>
        ) : (
          <p className="muted mt-1 text-xs">Kept on your profile only. It's never shown to anyone or used to contact you.</p>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" className="btn-primary px-5" disabled={saving}>
          {saving ? "Saving…" : submitLabel}
        </button>
        {message && (
          <p role="status" className="text-sm">
            {message}
          </p>
        )}
      </div>
    </form>
  );
}
