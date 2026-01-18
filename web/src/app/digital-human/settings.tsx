'use client'

import { useRef } from 'react';
import {
    Button,
    Modal,
    ModalContent,
    ModalHeader,
    ModalBody,
    ModalFooter,
    useDraggable,
    useDisclosure,
    Tabs, 
    Tab
} from "./components/ui-stub";
import { useSentioThemeStore } from '~/lib/store/sentio';
import { BasicTab } from './components/settings/basic';
import { ASRTab, TTSTab, AgentTab } from './components/settings/engine'
import { APP_TYPE } from '~/lib/protocol';

function FreedomSettingsTabs() {
    return (
        <Tabs aria-label="Settings">
            <Tab key='basic' title="Basic">
                <BasicTab />
            </Tab>
            <Tab key='asr' title="ASR">
                <ASRTab />
            </Tab>
            <Tab key='tts' title="TTS">
                <TTSTab />
            </Tab>
            <Tab key='agent' title="Agent">
                <AgentTab />
            </Tab>
        </Tabs>
    )
}


function SettingsTabs() {
    const { theme } = useSentioThemeStore();
    switch (theme) {
        case APP_TYPE.FREEDOM:
            return <FreedomSettingsTabs />
        default:
            return <FreedomSettingsTabs />
    }
}

export function Settings({ isOpen: open, onClose }: { isOpen: boolean, onClose: () => void }) {
    const { isOpen, onOpen, onOpenChange } = useDisclosure({ isOpen: open, onClose });
    const targetRef = useRef(null);
    const { moveProps } = useDraggable({ targetRef, isDisabled: !isOpen });
    return (
        <Modal
            isOpen={open}
            onClose={onClose}
            size="3xl"
        >
            <ModalHeader>Settings</ModalHeader>
            <ModalBody className="no-scrollbar h-[60vh]">
                <SettingsTabs />
            </ModalBody>
            <ModalFooter>
                <Button color="danger" variant="light" onPress={onClose}>
                    Close
                </Button>
            </ModalFooter>
        </Modal>
    )
}