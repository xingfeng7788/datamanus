'use client'

import { useState, useMemo, useRef, useEffect } from 'react';
import {
    Button,
    Modal,
    ModalContent,
    ModalHeader,
    ModalBody,
    ModalFooter,
    useDisclosure,
    Image,
    Tabs,
    Tab,
    Card,
    CardBody,
    CardFooter,
    Divider,
    Switch,
    Select,
    SelectItem,
    Link,
    useDraggable,
} from "./components/ui-stub";
import { useSentioBackgroundStore, useSentioCharacterStore } from '~/lib/store/sentio';
import { 
    BACKGROUND_TYPE, 
    ResourceModel, 
    CHARACTER_TYPE, 
    RESOURCE_TYPE
} from '~/lib/protocol';
import { BUSINESS_COOPERATION_URL } from '~/lib/constants';
import * as CONSTANTS from '~/lib/constants';
import { getSrcPath } from '~/lib/path';
import { useLive2D } from './hooks/live2d';
import clsx from 'clsx';


interface ResourceModelExtend extends ResourceModel {
    sub_type: BACKGROUND_TYPE | CHARACTER_TYPE
}

function ImagesList({
    current,
    descs,
    enable,
    showType,
    choiceFunc
}: {
    current: ResourceModel | null,
    descs: ResourceModelExtend[],
    enable: boolean,
    showType: BACKGROUND_TYPE | CHARACTER_TYPE,
    choiceFunc: (index: number | null) => void,
}) {
    const allTypes = [BACKGROUND_TYPE.ALL, CHARACTER_TYPE.ALL];
    return (
        <div className="gap-4 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 max-h-[500px] auto-rows-max p-1">
            {enable && descs.map((item, index) => (
                (item.sub_type == showType || allTypes.includes(showType)) && <Card
                    shadow="sm"
                    key={index}
                    isPressable
                    onPress={() => choiceFunc(index)}
                    className={clsx(
                        "text-small justify-between h-fit group transition-all duration-300 hover:-translate-y-1 hover:shadow-lg border-2",
                        {
                            'border-blue-500 bg-blue-50/50': !!current && item.resource_id == current.resource_id,
                            'border-transparent hover:border-blue-200': !current || item.resource_id != current.resource_id
                        }
                    )}
                >
                    <CardBody className="overflow-visible p-2">
                        {
                            item.link.endsWith('.mp4') ?
                            <div className="relative overflow-hidden rounded-lg aspect-square">
                                <video 
                                    className='w-full h-full object-cover transform group-hover:scale-110 transition-transform duration-500' 
                                    autoPlay 
                                    muted 
                                    loop
                                    poster={getSrcPath('image/loading.png')}
                                    src={item.link}
                                    style={{ pointerEvents: 'none' }}
                                />
                            </div>
                            :
                            <div className="relative overflow-hidden rounded-lg aspect-square">
                                <Image
                                    shadow="none"
                                    radius="none"
                                    width="100%"
                                    alt={item.name}
                                    className="w-full h-full object-cover transform group-hover:scale-110 transition-transform duration-500"
                                    src={item.link}
                                    style={{ objectFit: "cover" }}
                                />
                            </div>
                        }
                        
                    </CardBody>
                    <CardFooter className="text-small justify-center pt-2 pb-2 bg-transparent">
                        <b className="truncate px-2 text-gray-700 group-hover:text-blue-600 transition-colors">{item.name}</b>
                    </CardFooter>
                </Card>
            ))}
        </div>
    )
}

function BackgroundsTab() {
    const { background, setBackground } = useSentioBackgroundStore();
    const [enable, setEnable] = useState<boolean>(false);
    
    useEffect(() => {
        setEnable(background != null);
    }, [background]);

    const [bgType, setBgType] = useState<string>('全部');
    // bgType映射关系
    const bgTypeMap: Record<string, BACKGROUND_TYPE> = {
        '全部': BACKGROUND_TYPE.ALL,
        '静态': BACKGROUND_TYPE.STATIC,
        '动态': BACKGROUND_TYPE.DYNAMIC,
    };
    const getBackgrounds = (type: BACKGROUND_TYPE): ResourceModelExtend[] => {
        var backgrounds: ResourceModelExtend[] = [];
        // 静态图 / 动态图 处理
        const images = type == BACKGROUND_TYPE.STATIC ? CONSTANTS.SENTIO_BACKGROUND_STATIC_IMAGES : CONSTANTS.SENTIO_BACKGROUND_DYNAMIC_IMAGES;
        const imagePath = type == BACKGROUND_TYPE.STATIC ? CONSTANTS.SENTIO_BACKGROUND_STATIC_PATH : CONSTANTS.SENTIO_BACKGROUND_DYNAMIC_PATH;

        for (const image of images) {
            // 文件名字
            const name = image.split('.')[0];
            backgrounds.push({
                resource_id: `${type}_${image}`,
                type: RESOURCE_TYPE.BACKGROUND,
                sub_type: type,
                name: name,
                link: getSrcPath(`${imagePath}/${image}`),
            });
        }
        return backgrounds;
    }

    const staticBackgrounds = useMemo(() => getBackgrounds(BACKGROUND_TYPE.STATIC), []);
    const dynamicBackgrounds = useMemo(() => getBackgrounds(BACKGROUND_TYPE.DYNAMIC), []);
    const backgrounds = [...staticBackgrounds, ...dynamicBackgrounds];
    // 背景选择触发函数
    const choiceBackground = (index: number | null) => {
        if (index != null) {
            setBackground(backgrounds[index]);
        } else {
            setBackground(null);
        }
    }

    const onEnableChange = (isSelected: boolean) => {
        setEnable(isSelected);
        if (!isSelected) {
            choiceBackground(null);
        }
    }

    return (
        <Card className="bg-white/40 border-none shadow-none">
            <CardBody className="p-0">
                <div className='flex flex-col gap-6 max-h-[600px] overflow-y-auto p-1'>
                    <div className="flex items-center justify-between bg-white/50 p-4 rounded-2xl border border-white/40 shadow-sm backdrop-blur-sm">
                        <Switch defaultSelected={background != null} color="primary" onValueChange={onEnableChange}>启用背景</Switch>
                        {
                            enable && <div className='w-48'>
                                <Select
                                    name="bgTypeSelect"
                                    label="类型"
                                    key="Type"
                                    defaultSelectedKeys={[bgType]}
                                    onSelectionChange={(e: any) => setBgType(e.currentKey as string)}
                                >
                                    {
                                        Object.keys(bgTypeMap).map((key) => (
                                            <SelectItem key={key}>{key}</SelectItem>
                                        ))
                                    }
                                </Select>
                            </div>
                        }
                    </div>
                    
                    <ImagesList
                        current={background}
                        descs={backgrounds}
                        enable={enable}
                        showType={bgTypeMap[bgType]}
                        choiceFunc={choiceBackground}
                    />                    
                </div>
            </CardBody>
        </Card>
    )
}

function CharactersTab() {
    const { character, setCharacter } = useSentioCharacterStore();
    const [characterType, setCharacterType] = useState<string>('全部');
    const { setLive2dCharacter } = useLive2D();
    // 映射关系
    const characterTypeMap: Record<string, CHARACTER_TYPE> = {
        '全部': CHARACTER_TYPE.ALL,
        'IP专属': CHARACTER_TYPE.IP,
        '免费': CHARACTER_TYPE.FREE,
    };
    const getCharacters = (type: CHARACTER_TYPE): ResourceModelExtend[] => {
        var characters: ResourceModelExtend[] = [];
        // 静态图 / 动态图 处理
        const models = type == CHARACTER_TYPE.FREE ? CONSTANTS.SENTIO_CHARACTER_FREE_MODELS : CONSTANTS.SENTIO_CHARACTER_IP_MODELS;
        const modelPath = type == CHARACTER_TYPE.FREE ? CONSTANTS.SENTIO_CHARACTER_FREE_PATH : CONSTANTS.SENTIO_CHARACTER_IP_PATH;
        for (const model of models) {
            characters.push({
                resource_id: `${type}_${model}`,
                name: model,
                sub_type: type,
                link: getSrcPath(`${modelPath}/${model}/${model}.png`),
                type: RESOURCE_TYPE.CHARACTER
            });
        }
        return characters;
    }

    const freeCharacters = useMemo(() => getCharacters(CHARACTER_TYPE.FREE), [])
    const ipCharacters = useMemo(() => getCharacters(CHARACTER_TYPE.IP), []);
    const characters = [...freeCharacters, ...ipCharacters];

    const choiceCharacter = (index: number | null) => {
        if (index != null) {
            if (character?.name == characters[index].name && character?.resource_id == characters[index].resource_id) return;
            setCharacter(characters[index]);
            setLive2dCharacter(characters[index]);
        } else {
            setCharacter(null);
        }
    }


    return (
        <Card className="bg-white/40 border-none shadow-none">
            <CardBody className="p-0">
                <div className='flex flex-col gap-6 max-h-[600px] overflow-y-auto p-1'>
                    <div className='flex flex-row items-center justify-between bg-white/50 p-4 rounded-2xl border border-white/40 shadow-sm backdrop-blur-sm'>
                        <div className='w-48'>
                            <Select
                                name="characterTypeSelect"
                                label="类型"
                                key="Type"
                                defaultSelectedKeys={[characterType]}
                                onSelectionChange={(e: any) => setCharacterType(e.currentKey as string)}
                            >
                                {
                                    Object.keys(characterTypeMap).map((key) => (
                                        <SelectItem key={key}>{key}</SelectItem>
                                    ))
                                }
                            </Select>
                        </div>
                    </div>

                    <ImagesList
                        current={character}
                        descs={characters}
                        enable={true}
                        showType={characterTypeMap[characterType]}
                        choiceFunc={choiceCharacter}
                    />
                </div>
            </CardBody>
        </Card>
    )
}

function GalleryTabs() {
    return (
        <Tabs aria-label="资源库">
            <Tab key='characters' title="数字人">
                <CharactersTab />
            </Tab>
            <Tab key='backgrounds' title="背景">
                <BackgroundsTab />
            </Tab>
        </Tabs>
    )
}

export function Gallery({ isOpen: open, onClose }: { isOpen: boolean, onClose: () => void }) {
    const { isOpen, onOpen, onOpenChange } = useDisclosure({ isOpen: open, onClose });
    const targetRef = useRef(null);
    const { moveProps } = useDraggable({ targetRef, isDisabled: !isOpen });
    return (
        <Modal
            isOpen={open}
            onClose={onClose}
            size="5xl"
        >
            <ModalHeader className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">资源库</ModalHeader>
            <ModalBody className="h-[70vh] bg-gradient-to-br from-white/40 to-white/10">
                <GalleryTabs />
            </ModalBody>
            <ModalFooter>
                <Button color="danger" variant="light" onPress={onClose} className="hover:bg-red-50 font-medium">
                    关闭
                </Button>
            </ModalFooter>
        </Modal>
    )
}