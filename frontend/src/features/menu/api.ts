import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";

export const fetchMenu = () => answerOf(api.GET("/api/v1/menu"));
