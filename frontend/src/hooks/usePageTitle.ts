import { useEffect } from "react";
import { APP_CONFIG } from "../config";

const usePageTitle = (pageTitle: string) => {
  useEffect(() => {
    document.title = `${pageTitle} - ${APP_CONFIG.name}`;
    return () => {
      document.title = APP_CONFIG.name;
    };
  }, [pageTitle]);
};

export default usePageTitle;