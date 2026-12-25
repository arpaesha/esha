import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  requestPasswordReset,
  confirmPasswordReset,
  resendPasswordReset,
} from "../api/auth";
import { extractError } from "../utils/errors";
import PasswordInput from "../components/PasswordInput";
import usePageTitle from "../hooks/usePageTitle";
import "../styles/page-container.css";
import "./ForgotPassword.css";

type Step = "email" | "code";

const ForgotPassword: React.FC = () => {
  const navigate = useNavigate();
  usePageTitle("Reset Password");

  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<"success" | "error">("error");
  const [resendMessage, setResendMessage] = useState("");
  const [resendMessageType, setResendMessageType] = useState<"success" | "error">("success");

  const showError = (msg: string) => { setMessageType("error"); setMessage(msg); };
  const showSuccess = (msg: string) => { setMessageType("success"); setMessage(msg); };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setMessage("");
    try {
      await requestPasswordReset(email);
      setStep("code");
      showSuccess(`A reset code has been sent to ${email}.`);
    } catch (err) {
      showError(extractError(err, "Something went wrong. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage("");
    if (password !== confirmPassword) {
      showError("Passwords do not match.");
      return;
    }
    setIsLoading(true);
    try {
      await confirmPasswordReset(email, code, password);
      showSuccess("Password reset successfully! Redirecting to login...");
      setTimeout(() => navigate("/login"), 2000);
    } catch (err) {
      showError(extractError(err, "Something went wrong. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  const handleResend = async () => {
    setIsResending(true);
    setResendMessage("");
    try {
      await resendPasswordReset(email);
      setResendMessageType("success");
      setResendMessage("A new code has been sent.");
    } catch (err) {
      setResendMessageType("error");
      setResendMessage(extractError(err, "Could not resend. Please wait and try again."));
    } finally {
      setIsResending(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-content">
        <h1 className="page-title">
          {step === "email" ? "Reset password" : "Enter reset code"}
        </h1>
        <p className="page-subtitle">
          {step === "email"
            ? "We'll send a reset code to your email"
            : `Check ${email} for your 6-digit code`}
        </p>

        {step === "email" ? (
          <form onSubmit={handleRequestReset}>
            <div className="form-group">
              <label className="form-label">Email</label>
              <input
                type="email"
                className="form-input"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                disabled={isLoading}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={isLoading}>
              {isLoading ? <span className="spinner"></span> : "Send Reset Code"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleConfirmReset}>
            <div className="form-group">
              <label className="form-label">Reset Code</label>
              <input
                type="text"
                className="form-input verification-input"
                placeholder="000000"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                maxLength={6}
                disabled={isLoading}
              />
            </div>

            <div className="form-group">
              <PasswordInput
                label="New Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={isLoading}
                minLength={8}
              />
            </div>

            <div className="form-group">
              <PasswordInput
                label="Confirm New Password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={isLoading}
                minLength={8}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={isLoading || code.length !== 6}
            >
              {isLoading ? <span className="spinner"></span> : "Reset Password"}
            </button>

            <div className="form-link" style={{ marginTop: "0.75rem" }}>
              Didn't get a code?{" "}
              <button onClick={handleResend} disabled={isResending} className="link-button">
                {isResending ? "Sending..." : "Resend"}
              </button>
            </div>

            {resendMessage && (
              <div className={`message message-${resendMessageType}`}>{resendMessage}</div>
            )}
          </form>
        )}

        {message && (
          <div className={`message message-${messageType}`}>{message}</div>
        )}

        <div className="form-link">
          <Link to="/login">Back to login</Link>
        </div>
      </div>
    </div>
  );
};

export default ForgotPassword;