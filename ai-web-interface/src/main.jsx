
import React from "react";

//  connect React to the HTML page
import ReactDOM from "react-dom/client";

//  main App component (the big UI you built)
import App from "./App.jsx";

// loads the global CSS styles
import "./index.css";


// This finds the <div id="root"></div> inside index.html and tells React to render our App inside it
ReactDOM.createRoot(document.getElementById("root")).render(

  // StrictMode helps show warnings during development
  <React.StrictMode>

    {/* This loads your main App component */}
    <App />

  </React.StrictMode>
);
