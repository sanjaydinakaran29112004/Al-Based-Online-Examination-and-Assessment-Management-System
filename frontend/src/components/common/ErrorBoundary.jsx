import React from "react";

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected application error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-[#F4F7F9] p-6">
          <div className="bg-white border border-[#DCE4E8] rounded-xl p-8 max-w-md w-full text-center shadow-sm">
            <h2 className="text-xl font-bold text-[#172B36]">Something went wrong</h2>
            <p className="mt-2 text-sm text-[#64748B]">{this.state.message}</p>
            <button
              onClick={() => window.location.reload()}
              className="mt-5 h-[42px] px-5 bg-[#0F766E] text-white rounded-lg text-sm font-semibold hover:bg-[#0D655E]"
            >
              Reload Page
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
