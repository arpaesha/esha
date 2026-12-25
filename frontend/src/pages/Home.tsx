import React from "react";
import { APP_CONFIG } from "../config";
import usePageTitle from "../hooks/usePageTitle";
import "./Home.css";

const Word: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = "",
}) => (
  <span className={`word ${className}`}>
    <span className="word-inner">{children}</span>
  </span>
);

const Home: React.FC = () => {
  const { name, brandPrefix, description } = APP_CONFIG;
  usePageTitle("Home");

  const brandRemainder = brandPrefix ? name.slice(brandPrefix.length) : "";

  return (
    <div className="home-container">
      <div className="home-content">
        <span className="home-eyebrow">Authentication Template</span>

        <h1 className="home-title">
          {brandPrefix ? (
            <>
              <Word className="brand-highlight">{brandPrefix}</Word>
              {brandRemainder && <Word>{brandRemainder}</Word>}
            </>
          ) : (
            name.split(" ").map((w, i) => (
              <Word key={i}>{w}</Word>
            ))
          )}
        </h1>

        <p className="home-subtitle">{description}</p>

        <div className="home-features">
          <span className="feature-item">Email verification</span>
          <span className="feature-item">Password reset</span>
          <span className="feature-item">Session auth</span>
          <span className="feature-item">UUID primary keys</span>
          <span className="feature-item">Rate limiting</span>
        </div>
      </div>
    </div>
  );
};

export default Home;