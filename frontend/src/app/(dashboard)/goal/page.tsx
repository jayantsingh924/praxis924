"use client"

import { useEffect, useState } from "react"
import { GoalPreparationRoadmap } from "../../../components/goal-preparation-roadmap"
import { goalPathService, type GoalPath } from "../../../services/goal-path-service"
import { Loader2 } from "lucide-react"

export default function GoalPage() {
  const [goal, setGoal] = useState<GoalPath | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    goalPathService.current().then(setGoal).catch(() => setError(true))
  }, [])

  if (error) return <div className="mx-auto max-w-[920px] py-16 text-sm text-on-surface-variant">We couldn't load this goal yet. Try again.</div>
  if (!goal) return <div className="flex justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>

  return <GoalPreparationRoadmap goal={goal} />
}
