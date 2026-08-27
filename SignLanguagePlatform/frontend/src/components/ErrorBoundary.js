import React from "react";

/**
 * Safety net for the whole app: if any component throws during render
 * (an unexpected bug, a malformed API response, etc.), this shows a
 * friendly recovery screen with a "Try Again" button instead of a blank
 * white crashed page. Expected, everyday errors (wrong password, no
 * internet, invalid email) should never reach this -- they're handled
 * locally by the component that made the request (see Login.js /
 * Register.js's try/catch blocks). This is only the last-resort net for
 * genuinely unexpected failures.
 */
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    // eslint-disable-next-line no-console
    console.error("Unexpected UI error:", error, info);
  }

  handleReset = () => {
    this.setState({ hasError: false });
    window.location.href = "/login";
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen w-full flex items-center justify-center bg-slate-50 px-4">
          <div className="w-full max-w-md bg-white rounded-2xl shadow-xl p-8 text-center">
            <p className="text-4xl mb-3">⚠️</p>
            <h1 className="text-xl font-bold text-slate-800 mb-2">Something went wrong</h1>
            <p className="text-sm text-slate-500 mb-6">
              An unexpected error occurred. Please try again -- if this keeps happening, contact
              support.
            </p>
            <button
              onClick={this.handleReset}
              className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-6 py-2.5 rounded-lg transition"
            >
              Back to Login
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
