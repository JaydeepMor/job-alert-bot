import { describe, expect, it } from "vitest";
import { validateProfile } from "./validation";

const base = { fullName: "Priya Sharma", profileTitle: "", phoneCountry: "", phoneNumber: "" };

describe("profile validation", () => {
  it("accepts a valid profile and normalises the phone number", () => {
    const { value, errors } = validateProfile({ fullName: "  José  O'Neil-Smith ", profileTitle: "Senior DevOps Engineer", phoneCountry: "IN", phoneNumber: "98765 43210" });
    expect(errors).toEqual({});
    expect(value).toEqual({ full_name: "José O'Neil-Smith", profile_title: "Senior DevOps Engineer", phone_e164: "+919876543210", phone_country: "IN" });
  });

  it("accepts names in any script", () => {
    expect(validateProfile({ ...base, fullName: "प्रिया शर्मा" }).value?.full_name).toBe("प्रिया शर्मा");
  });

  it("requires a name without digits or symbols", () => {
    expect(validateProfile({ ...base, fullName: "" }).errors.fullName).toBeTruthy();
    expect(validateProfile({ ...base, fullName: "A" }).errors.fullName).toBeTruthy();
    expect(validateProfile({ ...base, fullName: "john123" }).errors.fullName).toBeTruthy();
    expect(validateProfile({ ...base, fullName: "<script>" }).errors.fullName).toBeTruthy();
  });

  it("rejects unsafe titles", () => {
    expect(validateProfile({ ...base, profileTitle: "<b>Dev</b>" }).errors.profileTitle).toBeTruthy();
  });

  it("checks the phone number against its country", () => {
    expect(validateProfile({ ...base, phoneCountry: "IN", phoneNumber: "12345" }).errors.phoneNumber).toBeTruthy();
    expect(validateProfile({ ...base, phoneCountry: "", phoneNumber: "9876543210" }).errors.phoneNumber).toBeTruthy();
    expect(validateProfile({ ...base, phoneCountry: "US", phoneNumber: "(201) 555-0123" }).value?.phone_e164).toBe("+12015550123");
  });

  it("leaves optional fields empty", () => {
    expect(validateProfile(base).value).toEqual({ full_name: "Priya Sharma", profile_title: null, phone_e164: null, phone_country: null });
  });
});
