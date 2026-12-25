import React from "react";
import { NavLink } from "react-router-dom";
import { Navbar as BSNavbar, Nav, Container } from "react-bootstrap";
import { useAuth } from "../contexts/AuthContext";
import { APP_CONFIG } from "../config";
import "./Navbar.css";

const Navbar: React.FC = () => {
  const { user } = useAuth();
  const { name, brandPrefix } = APP_CONFIG;
  const brandRemainder = brandPrefix ? name.slice(brandPrefix.length) : "";

  return (
    <BSNavbar className="custom-navbar py-3" variant="dark">
      <Container>
        <BSNavbar.Brand as={NavLink} to="/" className="navbar-brand-text">
          {brandPrefix ? (
            <>
              <span className="brand-highlight">{brandPrefix}</span>
              {brandRemainder}
            </>
          ) : (
            name
          )}
        </BSNavbar.Brand>

        <Nav className="ms-auto align-items-center">
          {!user ? (
            <>
              <Nav.Link as={NavLink} to="/login" className="nav-link-custom">
                <span className="nav-link-content">Login</span>
              </Nav.Link>
              <Nav.Link as={NavLink} to="/register" className="nav-link-custom">
                <span className="nav-link-content">Register</span>
              </Nav.Link>
            </>
          ) : (
            <Nav.Link
              as={NavLink}
              to="/profile"
              className="nav-link-custom nav-avatar-link"
              aria-label="Profile"
            >
              <div className="nav-avatar">
                {user.email.charAt(0).toUpperCase()}
              </div>
            </Nav.Link>
          )}
        </Nav>
      </Container>
    </BSNavbar>
  );
};

export default Navbar;