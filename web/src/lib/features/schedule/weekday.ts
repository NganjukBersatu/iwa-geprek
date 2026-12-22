/** The day of the week of a date, Monday is 0: the order of scheduleText.weekdays. */
export const weekdayOf = (iso: string): number => (new Date(`${iso}T00:00:00Z`).getUTCDay() + 6) % 7;
