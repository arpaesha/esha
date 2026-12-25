import React, { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { register, verifyEmail, resendVerification } from "../api/auth";
import { useAuth } from "../contexts/AuthContext";
import { extractError } from "../utils/errors";
import PasswordInput from "../components/PasswordInput";
import usePageTitle from "../hooks/usePageTitle";
import "../styles/page-container.css";
import "./Register.css";

interface RegisterErrors {
  email?: string[];
  password?: string[];
  confirm_password?: string[];
  non_field_errors?: string[];
  general?: string[];
}

const Register: React.FC = () => {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  usePageTitle("Register");

  const [formData, setFormData] = useState({ email: "", password: "", confirmPassword: "" });
  const [errors, setErrors] = useState<RegisterErrors>({});
  const [verificationCode, setVerificationCode] = useState("");
  const [verificationError, setVerificationError] = useState("");
  const [showVerification, setShowVerification] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [resendMessage, setResendMessage] = useState("");
  const [resendError, setResendError] = useState("");
  const [resendCooldown, setResendCooldown] = useState(0);

  const cooldownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => { if (cooldownRef.current) clearInterval(cooldownRef.current); };
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setErrors({});
    setMessage("");
    try {
      await register(formData.email, formData.password, formData.confirmPassword);
      setShowVerification(true);
      setMessage("Check your email for a verification code.");
    } catch (err: unknown) {
      if (err && typeof err === "object" && "response" in err) {
        const axiosErr = err as { response?: { status?: number; data?: RegisterErrors } };
        const status = axiosErr.response?.status;
        const data = axiosErr.response?.data;
        if (status === 429) {
          setErrors({ general: ["Too many attempts. Please wait a moment."] });
        } else {
          setErrors(data ?? { general: ["Registration failed. Please try again."] });
        }
      } else {
        setErrors({ general: ["Registration failed. Please try again."] });
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerify = async () => {
    setIsLoading(true);
    setVerificationError("");
    try {
      const res = await verifyEmail(formData.email, verificationCode);
      setUser(res.data);
      navigate("/profile", { replace: true });
    } catch (err) {
      setVerificationError(extractError(err, "Invalid verification code. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendCode = async () => {
    setResendMessage("");
    setResendError("");
    try {
      await resendVerification(formData.email);
      setResendMessage("A new code has been sent.");
      setResendCooldown(60);
      if (cooldownRef.current) clearInterval(cooldownRef.current);
      cooldownRef.current = setInterval(() => {
        setResendCooldown((prev) => {
          if (prev <= 1) { clearInterval(cooldownRef.current!); return 0; }
          return prev - 1;
        });
      }, 1000);
    } catch (err) {
      setResendError(extractError(err, "Please wait before requesting another code."));
    }
  };

  return (
    <div className="page-container">
      <div className="page-content">
        <h1 className="page-title">
          {showVerification ? "Check your email" : "Create account"}
        </h1>
        <p className="page-subtitle">
          {showVerification
            ? `Enter the 6-digit code sent to ${formData.email}`
            : "Get started in seconds"}
        </p>

        {!showVerification ? (
          <form onSubmit={handleRegister}>
            <div className="form-group">
              <label className="form-label">Email</label>
              <input
                type="email"
                name="email"
                className={`form-input ${errors.email ? "error" : ""}`}
                placeholder="you@example.com"
                value={formData.email}
                onChange={handleChange}
                required
                disabled={isLoading}
              />
              {errors.email && <div className="error-message">{errors.email[0]}</div>}
            </div>

            <div className="form-group">
              <PasswordInput
                name="password"
                label="Password"
                value={formData.password}
                onChange={handleChange}
                disabled={isLoading}
                className={errors.password ? "error" : ""}
              />
              {errors.password && <div className="error-message">{errors.password[0]}</div>}
            </div>

            <div className="form-group">
              <PasswordInput
                name="confirmPassword"
                label="Confirm Password"
                value={formData.confirmPassword}
                onChange={handleChange}
                disabled={isLoading}
                className={errors.confirm_password ? "error" : ""}
              />
              {errors.confirm_password && <div className="error-message">{errors.confirm_password[0]}</div>}
            </div>

            {errors.non_field_errors && <div className="error-message">{errors.non_field_errors[0]}</div>}
            {errors.general && <div className="error-message">{errors.general[0]}</div>}

            <button type="submit" className="btn btn-primary" disabled={isLoading}>
              {isLoading ? <span className="spinner"></span> : "Create Account"}
            </button>
          </form>
        ) : (
          <div className="verification-container">
            <div className="form-group">
              <label className="form-label">Verification Code</label>
              <input
                type="text"
                className="form-input verification-input"
                placeholder="000000"
                value={verificationCode}
                onChange={(e) =>
                  setVerificationCode(e.target.value.replace(/\D/g, "").slice(0, 6))
                }
                maxLength={6}
                disabled={isLoading}
              />
            </div>

            {verificationError && <div className="error-message">{verificationError}</div>}

            <button
              onClick={handleVerify}
              className="btn btn-primary"
              disabled={isLoading || verificationCode.length !== 6}
            >
              {isLoading ? <span className="spinner"></span> : "Verify Email"}
            </button>

            <button
              onClick={handleResendCode}
              className="btn btn-secondary"
              disabled={resendCooldown > 0 || isLoading}
              style={{ marginTop: "0.625rem" }}
            >
              {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : "Resend code"}
            </button>

            {resendMessage && <div className="message message-success">{resendMessage}</div>}
            {resendError && <div className="error-message">{resendError}</div>}
          </div>
        )}

        {message && <div className="message message-success">{message}</div>}

        {!showVerification && (
          <div className="form-link">
            Already have an account? <Link to="/login">Sign in</Link>
          </div>
        )}
      </div>
    </div>
  );
};

export default Register;