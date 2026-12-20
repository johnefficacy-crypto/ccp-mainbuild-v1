// SUPPORT-1: every word of the Help page's FAQ. Edit answers here; nothing
// else needs to change.
//
// group:  { id, title, requires?, items }
// item:   { id, q, a, links?, requires? }
//   a         paragraphs — strings, or a function of { prices } returning them
//   links     { label, to, account? }  account: true = only shown signed in
//   requires  "subscriptions" = shown only when Pro is switched on
//
// Prices are never written here. The one answer that names them gets them
// from the live plans.
import { FREE_TRIAL_DAYS, LEGAL_PATHS, REFUND_WINDOW_DAYS } from "../legal/legalContent";

export const SUPPORT_REPLY_LINE = "We reply within 1–2 working days.";

export function proPriceAnswer(prices) {
  if (!prices || prices.length === 0) {
    return ["Prices are shown on the Pro page. We couldn't load them just now, so please check there."];
  }
  const list = prices.map((p) => `${p.price} for ${p.term}`).join(", or ");
  return [`Pro costs ${list}. You pay once for the period you choose.`];
}

export const FAQ_GROUPS = [
  {
    id: "otp",
    title: "Sign-in code (OTP) not received",
    items: [
      {
        id: "otp-wait",
        q: "I didn't get the sign-in code. What should I do?",
        a: [
          "Wait a full 60 seconds first. Codes can take that long on a busy network.",
          "Check the number on screen, including the country code (+91 for India). If it is wrong, choose Change number and enter it again.",
          "Make sure the phone has signal and can receive SMS. Switching airplane mode on and off often helps.",
        ],
      },
      {
        id: "otp-dnd",
        q: "Does DND (Do Not Disturb) block the code?",
        a: [
          "It shouldn't. The code is a service message, which DND allows. Some carriers still delay it, so wait a minute before asking again.",
          "If SMS from other services reaches you but ours never does, email us with your carrier's name.",
        ],
      },
      {
        id: "otp-retry",
        q: "How often can I ask for a new code?",
        a: [
          "Once every 60 seconds, using Resend code. Only the newest code works.",
          "After several tries in a short time you may be asked to wait longer. That is a safety limit, and it clears on its own within the hour.",
        ],
      },
    ],
  },
  {
    id: "login",
    title: "Login and Google",
    items: [
      {
        id: "login-how",
        q: "How do I log in?",
        a: ["Enter your phone number and the 6-digit code we send, or choose Continue with Google. There is no password to remember."],
        links: [{ label: "Go to login", to: "/login" }],
      },
      {
        id: "login-google-vs-phone",
        q: "Should I use Google or my phone number?",
        a: [
          "Use the one you signed up with, every time. Google and phone sign-ins are separate accounts, so signing in the other way opens a new, empty account.",
          "If your plan or progress seems to be missing, sign out and sign in the way you first did.",
        ],
      },
      {
        id: "login-signout",
        q: "How do I sign out?",
        a: ["Open the round menu at the top right and choose Sign out. On a shared phone or computer, always sign out when you finish."],
      },
    ],
  },
  {
    id: "eligibility",
    title: "Eligibility looks wrong",
    items: [
      {
        id: "eligibility-fields",
        q: "Which details decide whether I am eligible?",
        a: [
          "Your date of birth, gender, category, PwBD and ex-serviceman status, domicile, education (level, subject, marks, result date), work experience and attempts already used.",
          "Eligibility is worked out from these and the rules in the official notification. Nothing is guessed.",
        ],
        links: [{ label: "Open my profile", to: "/app/profile", account: true }],
      },
      {
        id: "eligibility-fix",
        q: "It says I'm not eligible, but I think I am. How do I fix it?",
        a: [
          "Open the exam on the Eligibility page. It names the rule you did not meet and the profile detail it used.",
          "Correct that detail in your profile and save. Eligibility updates straight away.",
          "If your details are right and the result still looks wrong, email us with the exam's name.",
        ],
        links: [{ label: "Open eligibility", to: "/app/eligibility", account: true }],
      },
      {
        id: "eligibility-official",
        q: "Can I rely on this to apply?",
        a: [
          "Use it to shortlist, then always confirm with the official notification before you apply or pay a fee. The recruiting body's notification is the final word.",
        ],
      },
    ],
  },
  {
    id: "alerts",
    title: "Alerts",
    items: [
      {
        id: "alerts-how",
        q: "How do deadline and new-vacancy alerts work?",
        a: [
          "When a new recruitment matches your profile, or a deadline is coming up for one you saved or track, we add it to Notifications.",
          "If you gave an email address, we can email it as well.",
        ],
        links: [{ label: "Open notifications", to: "/app/notifications", account: true }],
      },
      {
        id: "alerts-preferences",
        q: "How do I change or stop alerts?",
        a: ["Open Notification preferences and choose which alerts you want and how you get them. Changes apply from the next alert."],
        links: [{ label: "Notification preferences", to: "/app/notifications/preferences", account: true }],
      },
    ],
  },
  {
    id: "study-plan",
    title: "Study plan",
    items: [
      {
        id: "plan-how",
        q: "How is my study plan made?",
        a: ["From your exam's syllabus, your exam date and the hours you said you can study. Today shows what to do now, and the plan adjusts as you finish or miss tasks."],
        links: [{ label: "Open my study plan", to: "/app/study", account: true }],
      },
      {
        id: "plan-syllabus-soon",
        q: "Why does my exam say “Syllabus coming soon”?",
        a: [
          "We build a plan only from a syllabus we have checked. For this exam that check isn't finished, so there is no plan yet.",
          "You can still use eligibility, alerts and previous-year questions where they exist, or switch to a related exam that is ready and switch back later.",
        ],
      },
    ],
  },
  {
    id: "mocks",
    title: "Mocks",
    items: [
      {
        id: "mocks-resume",
        q: "My internet dropped during a mock. Did I lose it?",
        a: [
          "No. Answers are saved as you go. Open Mocks and continue the same attempt.",
          "The clock keeps running while you are away, as it would in the exam hall. If time runs out, the mock is submitted with the answers saved so far.",
        ],
        links: [{ label: "Open mocks", to: "/app/study/mocks", account: true }],
      },
      {
        id: "mocks-unavailable",
        q: "Why can't I start a mock?",
        a: [
          "A mock opens only when there are enough checked questions for your exam's pattern. For some exams that is not ready yet.",
          "If you have an unfinished attempt, finish or submit it first.",
        ],
      },
      {
        id: "mocks-free-limit",
        requires: "subscriptions",
        q: "It says I've used my mocks for the month.",
        a: ["The Free plan includes 2 full mocks and 4 short mocks a month. The count resets at the start of next month. Pro has no limit."],
        links: [{ label: "See Pro", to: "/app/pricing", account: true }],
      },
    ],
  },
  {
    id: "pro",
    title: "Pro",
    requires: "subscriptions",
    items: [
      {
        id: "pro-included",
        q: "What do I get with Pro?",
        a: [
          "Unlimited practice questions and mocks, the adaptive mock built around your weak topics, mistake analysis on every mock, 50 AI messages a day, study plans for up to 3 exams, and editing your plan by hand.",
          "Eligibility checks, alerts, exam pages, notes and the community stay free.",
        ],
        links: [{ label: "See Pro", to: "/app/pricing", account: true }],
      },
      {
        id: "pro-trial",
        q: "Is there a free trial?",
        a: [
          `Yes. You can try Pro free for ${FREE_TRIAL_DAYS} days, once. It starts only when you choose to start it, and it ends on its own with no charge.`,
        ],
      },
      {
        id: "pro-price",
        q: "How much does Pro cost?",
        a: ({ prices }) => proPriceAnswer(prices),
        links: [{ label: "See Pro", to: "/app/pricing", account: true }],
      },
      {
        id: "pro-renewal",
        q: "Will I be charged again automatically?",
        a: ["No. Each purchase is a one-time payment for a fixed period. Pro does not renew by itself, so there is nothing to cancel."],
      },
      {
        id: "pro-refund",
        q: "Can I get a refund?",
        a: [`You can ask within ${REFUND_WINDOW_DAYS} days of paying if you have barely used Pro. The refund policy has the exact conditions and how to ask.`],
        links: [{ label: "Refund policy", to: LEGAL_PATHS.refund }],
      },
      {
        id: "pro-payment-failed",
        q: "My payment failed, or money was debited but I don't have Pro.",
        a: [
          "If the payment failed, nothing is charged, and you can try again from the Pro page.",
          "If money left your account and Pro is not active after a few minutes, email us with the payment time and amount. Banks usually reverse a failed debit within a few working days.",
        ],
      },
    ],
  },
  {
    id: "ai",
    title: "AI copilot",
    items: [
      {
        id: "ai-limits",
        q: "Is there a limit on AI messages?",
        a: ["Yes, there is a daily limit, and it resets every day. The copilot tells you when you reach it."],
        links: [{ label: "Open the AI copilot", to: "/app/ai", account: true }],
      },
      {
        id: "ai-wrong",
        q: "Can the AI copilot be wrong?",
        a: [
          "Yes. It can make mistakes, including in facts, dates and calculations. Treat it as a study helper and check anything important against your books or the official source.",
          "It never decides your eligibility. That always comes from the notification's rules.",
        ],
      },
    ],
  },
  {
    id: "community",
    title: "Community",
    items: [
      {
        id: "community-report",
        q: "How do I report a post?",
        a: ["Use Report on the post or reply and pick a reason. Our moderators review reports, and the person you report is not told who reported them."],
        links: [{ label: "Open community", to: "/app/community", account: true }],
      },
      {
        id: "community-groups",
        q: "What are groups and channels?",
        a: [
          "Channels are topic rooms inside a community space where anyone in that space can post. Groups are small study circles you join or create to keep each other on track.",
          "A group or channel that breaks the rules can be reported the same way as a post.",
        ],
        links: [{ label: "Open groups", to: "/app/groups", account: true }],
      },
    ],
  },
  {
    id: "your-data",
    title: "Your data",
    items: [
        {
          id: "data-download",
          q: "How do I get a copy of my data?",
          a: ["Open your profile, go to Your data and choose Download my data. You get a ZIP file of everything we hold about you. You can do this once every 24 hours."],
          links: [{ label: "Open my profile", to: "/app/profile?field=your_data", account: true }],
        },
        {
          id: "data-delete",
          q: "How do I delete my account?",
          a: [
            "Open your profile, go to Your data and choose Delete my account. Your account is disabled at once and erased after 7 days.",
            "If you change your mind within those 7 days, sign in again and choose Cancel deletion.",
          ],
          links: [{ label: "Open my profile", to: "/app/profile?field=your_data", account: true }],
        },
    ],
  },
];

export const SUPPORT_TOPICS = [
  "Sign-in code (OTP)",
  "Login",
  "Eligibility",
  "Alerts",
  "Study plan",
  "Mocks",
  "Payment or Pro",
  "AI copilot",
  "Community",
  "My data",
  "Something else",
];
