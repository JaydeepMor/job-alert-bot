import { isValidPhoneNumber, parsePhoneNumberWithError, type CountryCode } from "libphonenumber-js";

// Same rules as the database CHECK constraints in supabase/migrations.
const NAME_FORBIDDEN = /[0-9<>{}[\]@#$%^&*_=+|\\/~`"!?;:]/;
const TITLE_FORBIDDEN = /[<>{}[\]`\\]/;
// eslint-disable-next-line no-control-regex
const CONTROL = /[\u0000-\u001f\u007f]/;

export interface ProfileInput {
  fullName: string;
  profileTitle: string;
  phoneCountry: string;
  phoneNumber: string;
}

export interface ProfileErrors {
  fullName?: string;
  profileTitle?: string;
  phoneNumber?: string;
}

export interface CleanProfile {
  full_name: string;
  profile_title: string | null;
  phone_e164: string | null;
  phone_country: string | null;
}

export function validateProfile(input: ProfileInput): { errors: ProfileErrors; value?: CleanProfile } {
  const errors: ProfileErrors = {};
  const name = input.fullName.trim().replace(/\s+/g, " ");
  if (!name) errors.fullName = "Enter your name.";
  else if (name.length < 2 || name.length > 80) errors.fullName = "Use 2 to 80 characters.";
  else if (NAME_FORBIDDEN.test(name) || CONTROL.test(name)) errors.fullName = "Use letters, spaces, dots, apostrophes or hyphens only.";

  const title = input.profileTitle.trim().replace(/\s+/g, " ");
  if (title && (title.length < 2 || title.length > 100)) errors.profileTitle = "Use 2 to 100 characters, or leave it empty.";
  else if (title && (TITLE_FORBIDDEN.test(title) || CONTROL.test(title))) errors.profileTitle = "Remove characters such as < > { } [ ] or backslashes.";

  let phone: string | null = null;
  let phoneCountry: string | null = null;
  const rawPhone = input.phoneNumber.trim();
  if (rawPhone) {
    const country = input.phoneCountry as CountryCode;
    if (!input.phoneCountry) errors.phoneNumber = "Choose the country code for this number.";
    else if (!isValidPhoneNumber(rawPhone, country)) errors.phoneNumber = "This isn't a valid number for the selected country.";
    else {
      phone = parsePhoneNumberWithError(rawPhone, country).number;
      phoneCountry = input.phoneCountry;
    }
  }

  if (Object.keys(errors).length) return { errors };
  return {
    errors,
    value: { full_name: name, profile_title: title || null, phone_e164: phone, phone_country: phoneCountry },
  };
}
