import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { login } from "../api/auth";
import { useAuth } from "../contexts/AuthContext";
import { extractError } from "../utils/errors";
import PasswordInput from "../components/PasswordInput";
import usePageTitle from "../hooks/usePageTitle";
import "../styles/page-container.css";
import "./Login.css";

const Login: React.FC = () => {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  usePageTitle("Login");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [messageType, setMessageType] = useState<"success" | "error">("error");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setMessage("");

    try {
      const res = await login(email, password);
      setUser(res.data);
      setMessageType("success");
      setMessage("Welcome back!");
      setTimeout(() => navigate("/profile"), 1500);
    } catch (err) {
      setMessageType("error");
      setMessage(extractError(err, "Login failed. Please check your credentials."));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-content">
        <h1 className="page-title">Welcome back</h1>
        <p className="page-subtitle">Sign in to your account to continue</p>

        <form onSubmit={handleSubmit}>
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

          <div className="form-group">
            <PasswordInput
              label="Password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={isLoading}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={isLoading}>
            {isLoading ? <span className="spinner"></span> : "Sign In"}
          </button>
        </form>

        {message && (
          <div className={`message message-${messageType}`}>{message}</div>
        )}

        <div className="form-link" style={{ marginTop: "0.75rem" }}>
          <Link to="/forgot-password">Forgot your password?</Link>
        </div>

        <div className="form-link">
          No account? <Link to="/register">Create one</Link>
        </div>
      </div>
    </div>
  );
};

export default Login;