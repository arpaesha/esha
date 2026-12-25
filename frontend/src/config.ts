/**
 * App-wide configuration.
 *
 * This is the only file you need to edit when using this template
 * for a new project. Change the values below and every component
 * that displays branding will update automatically.
 */
export const APP_CONFIG = {
  /* Full application name */
  name: "YourApp",

  /*
   * The portion of the brand name rendered in the accent colour.
   * Example: name="YourApp", brandPrefix="Your"
   * renders as:  [Your]App  where [Your] is highlighted.
   *
   * Set brandPrefix="" to render the full name without a highlight split.
   */
  brandPrefix: "Your",

  /* Short tagline displayed on the home page. */
  tagline: "Your app tagline here.",

  /* Longer description displayed on the home page. */
  description: "Replace this with a short description of what your app does.",
} as const;