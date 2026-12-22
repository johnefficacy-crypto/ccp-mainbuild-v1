import React from "react";
import PropTypes from "prop-types";
import { Link, useLocation } from "react-router-dom";
import { HELP_PATH, PUBLIC_HELP_PATH } from "./supportLinks";

// A link to the Help page that remembers which page it was opened from, so a
// support email can say so. `publicPage` for screens shown before sign-in.
export default function HelpLink({ children, publicPage, hash, className, testId, onClick }) {
  const { pathname } = useLocation();
  const base = publicPage ? PUBLIC_HELP_PATH : HELP_PATH;
  return (
    <Link
      to={hash ? `${base}#${hash}` : base}
      state={{ from: pathname }}
      className={className}
      data-testid={testId}
      onClick={onClick}
    >
      {children}
    </Link>
  );
}

HelpLink.propTypes = {
  children: PropTypes.node.isRequired,
  publicPage: PropTypes.bool,
  hash: PropTypes.string,
  className: PropTypes.string,
  testId: PropTypes.string,
  onClick: PropTypes.func,
};

HelpLink.defaultProps = {
  publicPage: false,
  hash: undefined,
  className: "link-under",
  testId: undefined,
  onClick: undefined,
};
