import axios from "axios";

axios.defaults.withCredentials = true;
axios.defaults.xsrfCookieName = "csrftoken";
axios.defaults.xsrfHeaderName = "X-CSRFToken";

const API_URL = "/api/v1/auth";

export const register = (
  email: string,
  password: string,
  confirmPassword: string,
) =>
  axios.post(`${API_URL}/register/`, {
    email,
    password,
    confirm_password: confirmPassword,
  });

export const verifyEmail = (email: string, code: string) =>
  axios.post(`${API_URL}/verify-email/`, { email, code });

export const resendVerification = (email: string) =>
  axios.post(`${API_URL}/resend-verification/`, { email });

export const login = (email: string, password: string) =>
  axios.post(`${API_URL}/login/`, { email, password });

export const logout = () =>
  axios.post(`${API_URL}/logout/`);

export const getMe = () =>
  axios.get(`${API_URL}/me/`);

export const requestPasswordReset = (email: string) =>
  axios.post(`${API_URL}/password-reset/`, { email });

export const confirmPasswordReset = (
  email: string,
  code: string,
  password: string,
) =>
  axios.post(`${API_URL}/password-reset-confirm/`, { email, code, password });

export const resendPasswordReset = (email: string) =>
  axios.post(`${API_URL}/password-reset-resend/`, { email });

export const deleteAccount = (password: string) =>
  axios.post(`${API_URL}/delete-account/`, { password });