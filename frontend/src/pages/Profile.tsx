import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { logout as logoutApi, deleteAccount } from "../api/auth";
import { extractError } from "../utils/errors";
import PasswordInput from "../components/PasswordInput";
import usePageTitle from "../hooks/usePageTitle";
import "../styles/page-container.css";
import "./Profile.css";

const Profile: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  usePageTitle("Profile");

  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const [isDeleting, setIsDeleting] = useState(false);

  const handleLogout = async () => {
    setIsLoggingOut(true);
    try {
      await logoutApi();
    } catch (err) {
      console.error("Logout API call failed:", err);
    } finally {
      logout();
      navigate("/login");
    }
  };

  const handleDeleteAccount = async () => {
    setIsDeleting(true);
    setDeleteError("");
    try {
      await deleteAccount(deletePassword);
      logout();
      navigate("/login");
    } catch (err) {
      setDeleteError(extractError(err, "Failed to delete account. Please try again."));
    } finally {
      setIsDeleting(false);
    }
  };

  const handleCancelDelete = () => {
    setShowDeleteConfirm(false);
    setDeletePassword("");
    setDeleteError("");
  };

  if (!user) return null;

  const username = user.email.split("@")[0];
  const initial = username.charAt(0).toUpperCase();

  return (
    <div className="page-container">
      <div className="page-content profile-content">

        {/* ── Avatar + identity ── */}
        <div className="profile-hero">
          <div className="profile-avatar">{initial}</div>
          <div className="profile-identity">
            <div className="profile-username">{username}</div>
            <div className="profile-email">{user.email}</div>
          </div>
        </div>

        {/* ── Account info rows ── */}
        <div className="profile-info">
          <div className="info-item">
            <span className="info-label">Email</span>
            <span className="info-value">{user.email}</span>
          </div>
          <div className="info-item info-item-last">
            <span className="info-label">Member since</span>
            <span className="info-value">
              {new Date().toLocaleDateString("en-US", { month: "long", year: "numeric" })}
            </span>
          </div>
        </div>

        <button
          onClick={handleLogout}
          disabled={isLoggingOut}
          className="signout-link"
        >
          {isLoggingOut ? "Signing out…" : "Sign out"}
        </button>

        {/* ── Danger zone ── */}
        <div className="danger-zone">
          {!showDeleteConfirm ? (
            <button
              onClick={() => setShowDeleteConfirm(true)}
              className="delete-trigger"
            >
              Delete account
            </button>
          ) : (
            <div className="delete-confirm">
              <p className="delete-confirm-title">Delete account</p>
              <p className="delete-confirm-text">
                This is permanent and cannot be undone.
                Enter your password to confirm.
              </p>

              <div className="form-group">
                <PasswordInput
                  label="Password"
                  placeholder="••••••••"
                  value={deletePassword}
                  onChange={(e) => setDeletePassword(e.target.value)}
                  disabled={isDeleting}
                />
              </div>

              {deleteError && (
                <div className="error-message">{deleteError}</div>
              )}

              <div className="delete-actions">
                <button
                  onClick={handleDeleteAccount}
                  disabled={isDeleting || !deletePassword}
                  className="btn-delete-confirm"
                >
                  {isDeleting ? <span className="spinner"></span> : "Delete account"}
                </button>
                <button
                  onClick={handleCancelDelete}
                  disabled={isDeleting}
                  className="btn-delete-cancel"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>

      </div>
    </div>
  );
};

export default Profile;